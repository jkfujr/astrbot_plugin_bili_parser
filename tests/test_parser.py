import importlib
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest


# AstrBot 在 import 时会按 ASTRBOT_ROOT（缺省为当前工作目录）生成 data 目录，
# 指向临时目录以免在插件仓库中留下运行时文件。
os.environ.setdefault("ASTRBOT_ROOT", tempfile.mkdtemp(prefix="astrbot-test-root-"))

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WORKSPACE_ROOT))
sys.path.insert(0, str(WORKSPACE_ROOT / "AstrBot"))

original_cwd = Path.cwd()
os.chdir(WORKSPACE_ROOT)
try:
    parser_module = importlib.import_module("astrbot-plugin-bili-parser.core.parser")
    api_module = importlib.import_module("astrbot-plugin-bili-parser.core.api")
    main_module = importlib.import_module("astrbot-plugin-bili-parser.main")
    components_module = importlib.import_module("astrbot.api.message_components")
finally:
    os.chdir(original_cwd)

BiliLinkParser = parser_module.BiliLinkParser
Link = parser_module.Link
RedirectResult = api_module.RedirectResult
BiliAPIClient = api_module.BiliAPIClient
BiliNetworkError = api_module.BiliNetworkError
BiliParser = main_module.BiliParser
Comp = components_module


QQ_IMAGE_URL = (
    "https://multimedia.nt.qq.com.cn/download?appid=1407"
    "&fileid=EhSUAmFgP_QAUTxcbWSezLADRJbruxj23Qsg_woo"
    "&rkey=CAMSMG3KWj0TUVJ2vN2dPTN8FRhHp5uicqKlObi_AU4__Xd43UIYx"
)

# 用户消息中实际出现的三条 bili2233.cn 分享短链及其跳转目标（BV 号已联网核对）
BILI2233_SHARE_MESSAGE = (
    "【绷不住了只能说崩铁内鬼的画风依旧权威-哔哩哔哩】 https://bili2233.cn/1M5JN2h\n"
    "【这种bug是属于人类的艺术品！把所有人都骗过了的bug？！-哔哩哔哩】 https://bili2233.cn/Ge8OQRj\n"
    "【爆丸小子再创新高…-哔哩哔哩】 https://bili2233.cn/Wex4vCA"
)

BILI2233_SHARE_TARGETS = {
    "1M5JN2h": "https://www.bilibili.com/video/BV1aNywzXENj/?-Arouter=story&p=1",
    "Ge8OQRj": "https://www.bilibili.com/video/BV1C2yAzCEdf/?-Arouter=story&p=1",
    "Wex4vCA": "https://www.bilibili.com/video/BV1evMc62EFR/?-Arouter=story&p=1",
}


def make_parser(audio_full_url=False):
    return BiliLinkParser(
        {
            "audio": {"enable": True, "full_url": audio_full_url},
            "short_link": {"enable": True},
        }
    )


def test_card_ignores_qq_image_url_with_audio_token():
    parser = make_parser(audio_full_url=False)

    links = parser.extract_card_links(
        {"message": [{"type": "image", "data": {"url": QQ_IMAGE_URL}}]}
    )

    assert links == []


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.bilibili.com/video/BV17M3R61EuZ/", Link("Video", "BV17M3R61EuZ")),
        ("https://live.bilibili.com/12345", Link("Live", "12345")),
        ("https://www.bilibili.com/read/cv67890", Link("Article", "67890")),
        ("https://www.bilibili.com/audio/au12345", Link("Audio", "12345")),
        ("https://b23.tv/AbC123", Link("Short", "AbC123", {"host": "b23.tv"})),
    ],
)
def test_card_extracts_supported_full_urls(url, expected):
    parser = make_parser(audio_full_url=False)

    assert parser.extract_card_links({"url": url}) == [expected]


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "https://m.bilibili.com/video/BV17M3R61EuZ/",
            Link("Video", "BV17M3R61EuZ"),
        ),
        (
            "https://m.bilibili.com/opus/1234043764615413778",
            Link("Opus", "1234043764615413778"),
        ),
    ],
)
def test_extracts_supported_mobile_urls(url, expected):
    parser = make_parser()

    assert parser.extract_links(url) == [expected]


@pytest.mark.parametrize(
    "host",
    ["b23.tv", "bili22.cn", "bili23.cn", "bili33.cn", "bili2233.cn"],
)
def test_extracts_short_link_from_every_share_host(host):
    parser = make_parser()

    assert parser.extract_links(f"https://{host}/1M5JN2h") == [
        Link("Short", "1M5JN2h", {"host": host})
    ]


def test_extracts_bare_short_link_without_scheme():
    parser = make_parser()

    assert parser.extract_links("看这个 bili2233.cn/Wex4vCA 笑死") == [
        Link("Short", "Wex4vCA", {"host": "bili2233.cn"})
    ]


def test_share_host_is_normalized_to_lowercase():
    parser = make_parser()

    assert parser.extract_links("https://BILI2233.CN/1M5JN2h") == [
        Link("Short", "1M5JN2h", {"host": "bili2233.cn"})
    ]


def test_extracts_all_three_bili2233_share_links_in_order():
    parser = make_parser()

    assert parser.extract_links(BILI2233_SHARE_MESSAGE) == [
        Link("Short", "1M5JN2h", {"host": "bili2233.cn"}),
        Link("Short", "Ge8OQRj", {"host": "bili2233.cn"}),
        Link("Short", "Wex4vCA", {"host": "bili2233.cn"}),
    ]


# b23.tv/PysIyuM 实测 302 到带语言段的地址，B 站会按访问者地区/语言生成本地化路径
BILI_LOCALIZED_SHARE_URL = (
    "https://www.bilibili.com/ja/video/BV1Xw411J7X5/?"
    "buvid=Y049BE087DAD9C504EAC97C7909033CED47E&share_source=COPY&unique_k=PysIyuM"
)
BILI_LOCALIZED_SHARE_MESSAGE = (
    "【大叔牌刷沙机+区块加载器，逐步分享，外加自动关机小装置 java MC 1.20 "
    "还可刷铁砧，刷混凝土粉末，刷砂砾-ビリビリ】 https://b23.tv/PysIyuM"
)


def test_extracts_localized_video_url_from_short_link_redirect_target():
    parser = make_parser()

    assert parser.extract_links(BILI_LOCALIZED_SHARE_URL) == [
        Link("Video", "BV1Xw411J7X5")
    ]


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.bilibili.com/ja/video/BV1Xw411J7X5/", Link("Video", "BV1Xw411J7X5")),
        ("https://www.bilibili.com/en/video/BV1Xw411J7X5/", Link("Video", "BV1Xw411J7X5")),
        ("https://www.bilibili.com/zh-Hans/video/BV1Xw411J7X5/", Link("Video", "BV1Xw411J7X5")),
        ("https://m.bilibili.com/ja/video/av170001", Link("Video", "av170001")),
        ("https://www.bilibili.com/ja/opus/1234043764615413778", Link("Opus", "1234043764615413778")),
        ("https://www.bilibili.com/en/bangumi/play/ep12345", Link("BangumiEp", "ep12345")),
        ("https://www.bilibili.com/ja/bangumi/play/ss12345", Link("BangumiSs", "ss12345")),
        ("https://www.bilibili.com/ja/bangumi/media/md28228376", Link("BangumiMd", "md28228376")),
        ("https://www.bilibili.com/ja/read/cv67890", Link("Article", "67890")),
        ("https://www.bilibili.com/zh-Hans/space/12345", Link("Space", "12345")),
        ("https://www.bilibili.com/ja/audio/au12345", Link("Audio", "12345")),
        ("https://live.bilibili.com/ja/h5/12345", Link("Live", "12345")),
        ("https://space.bilibili.com/en/12345", Link("Space", "12345")),
    ],
)
def test_extracts_localized_bili_urls(url, expected):
    parser = make_parser(audio_full_url=True)

    assert parser.extract_links(url) == [expected]


def test_card_extracts_localized_video_url():
    parser = make_parser()

    assert parser.extract_card_links(
        {"meta": {"detail_1": {"qqdocurl": BILI_LOCALIZED_SHARE_URL}}}
    ) == [Link("Video", "BV1Xw411J7X5")]


def test_extracts_localized_video_comment_link():
    parser = make_parser()

    links = parser.extract_links(
        "https://www.bilibili.com/ja/video/BV1Xw411J7X5/?comment_root_id=987654321"
    )

    assert links == [Link("VideoComment", "BV1Xw411J7X5", {"root_id": "987654321"})]


def test_card_extracts_bili2233_share_link():
    parser = make_parser()

    links = parser.extract_card_links(
        {"meta": {"detail_1": {"qqdocurl": "https://bili2233.cn/Ge8OQRj"}}}
    )

    assert links == [Link("Short", "Ge8OQRj", {"host": "bili2233.cn"})]


def test_same_short_code_on_different_hosts_is_deduplicated():
    parser = make_parser()

    links = parser.extract_links(
        "https://b23.tv/1M5JN2h https://bili2233.cn/1M5JN2h"
    )

    assert links == [Link("Short", "1M5JN2h", {"host": "b23.tv"})]


@pytest.mark.parametrize(
    "url",
    [
        "https://evilb23.tv/AbC123",
        "https://b23.tv.example.com/AbC123",
        "https://bili2233.com.cn/AbC123",
        "https://mybili2233.cn/AbC123",
    ],
)
def test_short_link_rejects_lookalike_hosts(url):
    parser = make_parser()

    assert parser.extract_links(url) == []


def test_card_extracts_url_from_stringified_nested_json():
    parser = make_parser()
    payload = {
        "data": json.dumps(
            {"jumpUrl": "https://www.bilibili.com/video/BV17M3R61EuZ/"}
        )
    }

    assert parser.extract_card_links(payload) == [Link("Video", "BV17M3R61EuZ")]


@pytest.mark.parametrize(
    "url",
    [
        QQ_IMAGE_URL,
        "https://example.com/download_AU4_",
        "https://evilbilibili.com/video/BV17M3R61EuZ/",
        "www.bilibili.com/audio/au12345",
    ],
)
def test_card_rejects_non_bili_or_incomplete_urls(url):
    parser = make_parser(audio_full_url=False)

    assert parser.extract_card_links({"url": url}) == []


def test_text_keeps_bare_audio_id_configuration():
    assert make_parser(audio_full_url=False).extract_links("audio au12345") == [
        Link("Audio", "12345")
    ]
    assert make_parser(audio_full_url=True).extract_links("audio au12345") == []


class FakeEvent:
    def __init__(self, message_str, messages, raw_message):
        self.message_str = message_str
        self._messages = messages
        self.message_obj = SimpleNamespace(raw_message=raw_message)

    def get_messages(self):
        return self._messages


def make_plugin(parser):
    plugin = object.__new__(BiliParser)
    plugin.config = {
        "json_card": {"enable": True},
        "basic": {"parse_limit": 3},
        "short_link": {"enable": False},
    }
    plugin.parser = parser
    return plugin


@pytest.mark.asyncio
async def test_event_does_not_scan_raw_message():
    parser = make_parser(audio_full_url=False)
    plugin = make_plugin(parser)
    event = FakeEvent("", [], {"message": [{"data": {"url": QQ_IMAGE_URL}}]})

    assert await plugin._extract_event_links(event, debug=False) == []


@pytest.mark.asyncio
async def test_event_extracts_normalized_json_component():
    parser = make_parser(audio_full_url=False)
    plugin = make_plugin(parser)
    component = Comp.Json(
        data={"url": "https://www.bilibili.com/video/BV17M3R61EuZ/"}
    )
    event = FakeEvent("", [component], {"url": QQ_IMAGE_URL})

    assert await plugin._extract_event_links(event, debug=False) == [
        Link("Video", "BV17M3R61EuZ")
    ]


@pytest.mark.asyncio
async def test_short_link_redirect_uses_full_url_patterns():
    parser = make_parser(audio_full_url=False)

    class APIClient:
        async def get_short_redir_url(self, link_id, host=""):
            assert link_id == "AbC123"
            return RedirectResult(
                "https://www.bilibili.com/video/BV17M3R61EuZ/",
                412,
                True,
            )

    links = await parser.resolve_short_links([Link("Short", "AbC123")], APIClient())

    assert links == [Link("Video", "BV17M3R61EuZ")]


@pytest.mark.asyncio
async def test_short_link_redirect_failure_is_dropped():
    parser = make_parser()

    class APIClient:
        async def get_short_redir_url(self, link_id, host=""):
            assert link_id == "AbC123"
            return RedirectResult("https://b23.tv/AbC123", 412, False)

    links = await parser.resolve_short_links([Link("Short", "AbC123")], APIClient())

    assert links == []


@pytest.mark.asyncio
async def test_short_link_api_rejects_error_without_redirect(monkeypatch):
    client = BiliAPIClient("browser-agent", SimpleNamespace(get_cookie=lambda: ""), {})

    async def request_url(*args, **kwargs):
        return RedirectResult("https://b23.tv/AbC123", 412, False)

    monkeypatch.setattr(client, "_request_url", request_url)

    assert await client.get_short_redir_url("AbC123") is None


@pytest.mark.asyncio
async def test_request_url_forwards_headers_to_transport(monkeypatch):
    client = BiliAPIClient("browser-agent", SimpleNamespace(get_cookie=lambda: ""), {})
    captured = {}

    async def request_url_once(method, url, **kwargs):
        captured.update(method=method, url=url, **kwargs)
        return RedirectResult(url, 200, False)

    monkeypatch.setattr(client, "_request_url_once", request_url_once)

    result = await client._request_url(
        "GET",
        "https://b23.tv/AbC123",
        headers={"User-Agent": "browser-agent"},
    )

    assert result.final_url == "https://b23.tv/AbC123"
    assert captured["headers"] == {"User-Agent": "browser-agent"}


@pytest.mark.asyncio
async def test_short_link_redirect_to_unsupported_url_is_dropped():
    parser = make_parser()

    class APIClient:
        async def get_short_redir_url(self, link_id, host=""):
            assert link_id == "AbC123"
            return RedirectResult("https://example.com/content/123", 200, True)

    links = await parser.resolve_short_links([Link("Short", "AbC123")], APIClient())

    assert links == []


@pytest.mark.asyncio
async def test_short_link_redirect_keeps_valid_links_when_another_fails():
    parser = make_parser()

    class APIClient:
        async def get_short_redir_url(self, link_id, host=""):
            if link_id == "Good123":
                return RedirectResult(
                    "https://m.bilibili.com/opus/1234043764615413778",
                    412,
                    True,
                )
            return None

    links = await parser.resolve_short_links(
        [Link("Short", "Good123"), Link("Short", "Bad123")],
        APIClient(),
    )

    assert links == [Link("Opus", "1234043764615413778")]


@pytest.mark.asyncio
async def test_short_link_request_uses_user_agent_without_cookie(monkeypatch):
    cookie_manager = SimpleNamespace(get_cookie=lambda: "SESSDATA=secret")
    client = BiliAPIClient("browser-agent", cookie_manager, {})
    captured = {}

    async def request_url(method, url, **kwargs):
        captured.update(method=method, url=url, **kwargs)
        return RedirectResult(
            "https://www.bilibili.com/opus/1234043764615413778",
            200,
            True,
        )

    monkeypatch.setattr(client, "_request_url", request_url)

    result = await client.get_short_redir_url("AbC123")

    assert result.final_url.endswith("/opus/1234043764615413778")
    assert captured["method"] == "GET"
    assert captured["headers"] == {
        "User-Agent": "browser-agent",
        "Referer": "https://www.bilibili.com",
    }


class FakeShortLinkClient:
    """按短链编码返回固定跳转结果的假 API 客户端。"""

    def __init__(self, targets=None):
        self.targets = BILI2233_SHARE_TARGETS if targets is None else targets
        self.calls = []

    async def get_short_redir_url(self, short_id, host=""):
        self.calls.append((short_id, host))
        target = self.targets.get(short_id)
        if not target:
            return None
        return RedirectResult(target, 302, True)


def make_message_plugin(api_client=None, parse_limit=3):
    plugin = make_plugin(make_parser())
    plugin.config["short_link"] = {"enable": True}
    plugin.config["basic"]["parse_limit"] = parse_limit
    plugin.api_client = api_client if api_client is not None else FakeShortLinkClient()
    return plugin


@pytest.mark.asyncio
async def test_message_flow_resolves_bili2233_share_links_to_videos():
    plugin = make_message_plugin()
    event = FakeEvent(BILI2233_SHARE_MESSAGE, [], {})

    links = await plugin._extract_event_links(event, debug=False)

    assert links == [
        Link("Video", "BV1aNywzXENj"),
        Link("Video", "BV1C2yAzCEdf"),
        Link("Video", "BV1evMc62EFR"),
    ]
    assert plugin.api_client.calls == [
        ("1M5JN2h", "bili2233.cn"),
        ("Ge8OQRj", "bili2233.cn"),
        ("Wex4vCA", "bili2233.cn"),
    ]


@pytest.mark.asyncio
async def test_message_flow_keeps_share_link_order_and_parse_limit():
    plugin = make_message_plugin(parse_limit=2)
    event = FakeEvent(BILI2233_SHARE_MESSAGE, [], {})

    links = await plugin._extract_event_links(event, debug=False)

    assert links == [Link("Video", "BV1aNywzXENj"), Link("Video", "BV1C2yAzCEdf")]


@pytest.mark.asyncio
async def test_short_link_resolution_forwards_share_host_to_api():
    parser = make_parser()
    seen = []

    class APIClient:
        async def get_short_redir_url(self, link_id, host=""):
            seen.append((link_id, host))
            return RedirectResult("https://www.bilibili.com/video/BV1aNywzXENj/", 302, True)

    links = await parser.resolve_short_links(
        [Link("Short", "1M5JN2h", {"host": "bili2233.cn"})],
        APIClient(),
    )

    assert links == [Link("Video", "BV1aNywzXENj")]
    assert seen == [("1M5JN2h", "bili2233.cn")]


@pytest.mark.asyncio
async def test_short_link_redirect_to_localized_path_is_resolved():
    parser = make_parser()

    class APIClient:
        async def get_short_redir_url(self, link_id, host=""):
            assert (link_id, host) == ("PysIyuM", "b23.tv")
            return RedirectResult(BILI_LOCALIZED_SHARE_URL, 200, True)

    links = await parser.resolve_short_links(
        [Link("Short", "PysIyuM", {"host": "b23.tv"})],
        APIClient(),
    )

    assert links == [Link("Video", "BV1Xw411J7X5")]


@pytest.mark.asyncio
async def test_message_flow_resolves_b23tv_short_link_redirecting_to_localized_path():
    api_client = FakeShortLinkClient({"PysIyuM": BILI_LOCALIZED_SHARE_URL})
    plugin = make_message_plugin(api_client=api_client)
    event = FakeEvent(BILI_LOCALIZED_SHARE_MESSAGE, [], {})

    links = await plugin._extract_event_links(event, debug=False)

    assert links == [Link("Video", "BV1Xw411J7X5")]
    assert api_client.calls == [("PysIyuM", "b23.tv")]


@pytest.mark.asyncio
async def test_short_link_api_uses_share_host_from_message(monkeypatch):
    client = BiliAPIClient("browser-agent", SimpleNamespace(get_cookie=lambda: ""), {})
    requested = []

    async def request_url(method, url, **kwargs):
        requested.append(url)
        return RedirectResult("https://www.bilibili.com/video/BV1aNywzXENj/", 302, True)

    monkeypatch.setattr(client, "_request_url", request_url)

    result = await client.get_short_redir_url("1M5JN2h", "bili2233.cn")

    assert result is not None and result.redirected is True
    assert requested == ["https://bili2233.cn/1M5JN2h"]


@pytest.mark.asyncio
async def test_short_link_api_falls_back_to_b23tv_when_share_host_fails(monkeypatch):
    client = BiliAPIClient("browser-agent", SimpleNamespace(get_cookie=lambda: ""), {})
    requested = []

    async def request_url(method, url, **kwargs):
        requested.append(url)
        if "bili2233.cn" in url:
            raise BiliNetworkError("请求失败", url=url)
        return RedirectResult("https://www.bilibili.com/video/BV1aNywzXENj/", 302, True)

    monkeypatch.setattr(client, "_request_url", request_url)

    result = await client.get_short_redir_url("1M5JN2h", "bili2233.cn")

    assert result is not None
    assert requested == ["https://bili2233.cn/1M5JN2h", "https://b23.tv/1M5JN2h"]


def test_share_host_normalization_rejects_untrusted_domains():
    client = BiliAPIClient("browser-agent", SimpleNamespace(get_cookie=lambda: ""), {})

    assert client._normalize_short_link_host("BILI2233.CN") == "bili2233.cn"
    assert client._normalize_short_link_host("https://b23.tv/AbC123") == "b23.tv"
    assert client._normalize_short_link_host("www.b23.tv") == "b23.tv"
    assert client._normalize_short_link_host("") == "b23.tv"
    assert client._normalize_short_link_host("evil.example.com") == "b23.tv"


@pytest.mark.asyncio
async def test_short_link_api_rejects_illegal_share_code(monkeypatch):
    client = BiliAPIClient("browser-agent", SimpleNamespace(get_cookie=lambda: ""), {})
    requested = []

    async def request_url(method, url, **kwargs):
        requested.append(url)
        return RedirectResult(url, 200, False)

    monkeypatch.setattr(client, "_request_url", request_url)

    assert await client.get_short_redir_url("../etc/passwd", "b23.tv") is None
    assert await client.get_short_redir_url("", "b23.tv") is None
    assert requested == []


@pytest.mark.asyncio
async def test_unknown_link_type_is_reported_without_fetching():
    plugin = object.__new__(BiliParser)
    plugin.fetch_methods = {}

    assert await plugin._fetch_link_data(Link("Unknown", "123"), debug=False) == (
        None,
        None,
    )


def make_render_plugin(pic_host="i0.hdslb.com"):
    import jinja2

    plugin = object.__new__(BiliParser)
    plugin.config = {
        "json_card": {"enable": False},
        "basic": {
            "parse_limit": 5,
            "show_quote": False,
            "custom_delimiter": "\n------\n",
        },
        "short_link": {"enable": False},
        "video": {"ret_preset": '{{ title }}\n<img src="{{ pic }}" />'},
    }
    plugin.parser = make_parser()
    plugin.env = jinja2.Environment()
    plugin.template_cache = {}
    plugin.template_keys = {"Video": ("video", "ret_preset")}

    async def fake_fetch(bvid):
        return {
            "code": 0,
            "data": {"title": f"标题-{bvid}", "pic": f"http://{pic_host}/{bvid}.jpg"},
        }

    plugin.fetch_methods = {"Video": lambda link: fake_fetch(link.id)}
    return plugin


class ChainEvent(FakeEvent):
    def __init__(self, message_str):
        super().__init__(message_str, [], {})
        self.message_obj = SimpleNamespace(message_id="fake-msg-id")

    def chain_result(self, chain):
        return SimpleNamespace(chain=chain)


@pytest.mark.asyncio
async def test_on_message_renders_all_links_concurrently_in_order():
    plugin = make_render_plugin()
    event = ChainEvent(
        "https://www.bilibili.com/video/BV1aNywzXENj/ "
        "https://www.bilibili.com/video/BV1C2yAzCEdf/"
    )

    results = [item async for item in plugin.on_message(event)]

    assert len(results) == 1
    chain = results[0].chain
    plain = "".join(getattr(component, "text", "") for component in chain)
    assert "标题-BV1aNywzXENj" in plain
    assert "标题-BV1C2yAzCEdf" in plain
    assert plain.index("BV1aNywzXENj") < plain.index("BV1C2yAzCEdf")
    assert len([c for c in chain if isinstance(c, Comp.Image)]) == 2


@pytest.mark.asyncio
async def test_on_message_failure_does_not_block_other_links(monkeypatch):
    plugin = make_render_plugin()

    async def failing_fetch(bvid):
        if bvid == "BV1aNywzXENj":
            return {"code": -404, "message": "啥都木有"}
        return {"code": 0, "data": {"title": f"标题-{bvid}", "pic": "http://i0.hdslb.com/x.jpg"}}

    plugin.fetch_methods = {"Video": lambda link: failing_fetch(link.id)}
    event = ChainEvent(
        "https://www.bilibili.com/video/BV1aNywzXENj/ "
        "https://www.bilibili.com/video/BV1evMc62EFR/"
    )

    results = [item async for item in plugin.on_message(event)]

    chain = results[0].chain
    plain = "".join(getattr(component, "text", "") for component in chain)
    assert "解析失败" in plain
    assert "标题-BV1evMc62EFR" in plain


def test_join_results_pads_legacy_delimiter_without_newline():
    plugin = make_render_plugin()
    plugin.config["basic"]["custom_delimiter"] = "------"

    assert plugin._join_results(["A", "B"]) == "A\n------\nB"


def test_join_results_keeps_newline_delimiter_and_single_result():
    plugin = make_render_plugin()
    plugin.config["basic"]["custom_delimiter"] = "\n======\n"

    assert plugin._join_results(["A", "B"]) == "A\n======\nB"
    assert plugin._join_results(["A"]) == "A"
