"""HTML generation helpers (ported from shopify_mail.py)."""

import html

DEFAULT_SPACER = 2
DEFAULT_IMAGE_SPACER = 3


def br(n=1) -> str:
    return "<br>" * max(0, int(n))


def safe_text(s: str) -> str:
    return html.escape(s or "", quote=False)


def normalize_newlines_to_br(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [safe_text(line) for line in text.split("\n")]
    return "<br>".join(lines)


def spacer_html(level: int) -> str:
    level = int(level or 0)
    return br(level) if level > 0 else ""


def gen_header(block: dict) -> str:
    href = block.get("href", "")
    src = block.get("src", "")
    alt = safe_text(block.get("alt", ""))
    w = int(block.get("width", 600))
    h = int(block.get("height", 100))
    space = spacer_html(block.get("spacer", DEFAULT_SPACER))
    return (
        "<!-- [BLOCK] header -->\n"
        f'<a href="{href}" target="_blank">\n'
        f'  <img src="{src}" alt="{alt}" width="{w}" height="{h}" border="0">\n'
        f"</a>{space}\n"
    )


def gen_image(block: dict) -> str:
    href = (block.get("href", "") or "").strip()
    src = block.get("src", "")
    w = int(block.get("width", 600))
    alt = safe_text(block.get("alt", ""))
    alt_attr = f' alt="{alt}"' if alt else ""
    space = spacer_html(block.get("spacer", DEFAULT_IMAGE_SPACER))

    if not href:
        return (
            "<!-- [BLOCK] image -->\n"
            f'<img src="{src}"{alt_attr} width="{w}" border="0">{space}\n'
        )

    return (
        "<!-- [BLOCK] image_link -->\n"
        f'<a href="{href}" target="_blank">\n'
        f'  <img src="{src}"{alt_attr} width="{w}" border="0">\n'
        f"</a>{space}\n"
    )


def gen_text(block: dict) -> str:
    size = block.get("size", "+2")
    strong = bool(block.get("strong", True))
    text = normalize_newlines_to_br(block.get("text", ""))
    space = spacer_html(block.get("spacer", DEFAULT_SPACER))
    inner = text
    if strong:
        inner = f"<strong>\n{inner}\n</strong>"
    return (
        "<!-- [BLOCK] text -->\n"
        f'<font size="{size}">{inner}</font>{space}\n'
    )


def gen_banners(block: dict) -> str:
    section_src = block.get("section_src", "")
    section_width = int(block.get("section_width", 600))
    section_space = spacer_html(block.get("section_spacer", 1))

    items = block.get("items", []) or []
    item_space = spacer_html(block.get("item_spacer", DEFAULT_IMAGE_SPACER))

    out = ["<!-- [BLOCK] feature_banners -->\n"]
    if section_src:
        out.append(
            f'<img src="{section_src}" width="{section_width}" border="0">{section_space}\n'
        )

    for it in items:
        href = it.get("href", "")
        src = it.get("src", "")
        w = int(it.get("width", 600))
        out.append(
            f'<a href="{href}" target="_blank">\n'
            f'  <img src="{src}" width="{w}" border="0">\n'
            f"</a>{item_space}\n"
        )
    return "".join(out)


def gen_product(block: dict) -> str:
    href = block.get("href", "")
    src = block.get("src", "")
    w = int(block.get("width", 600))
    name = safe_text(block.get("name_text", ""))
    price = block.get("price", "")
    price_suffix = block.get("price_suffix", "円(税込)")
    lead = block.get("price_lead", "お買い得プライス⇒")
    space = spacer_html(block.get("spacer", DEFAULT_SPACER))

    price_str = safe_text(str(price)) if price != "" else ""
    line = ""
    if name or price_str:
        line = (
            "<br>\n"
            "<b>\n"
            f'<font size="4">{name}</font><br>\n'
            f'<font size="6" color="#CC0000">{safe_text(lead)}{price_str}{safe_text(price_suffix)}</font>\n'
            "</b>\n"
        )

    return (
        "<!-- [BLOCK] product -->\n"
        f'<a href="{href}" target="_blank">\n'
        f'  <img src="{src}" width="{w}" border="0">\n'
        f"</a>\n"
        f"{line}{space}\n"
    )


def gen_footer(block: dict) -> str:
    logo_href = block.get("logo_href", "")
    logo_src = block.get("logo_src", "")
    copy_text = (block.get("copyright", "&copy; DAQ Co.Ltd.") or "").replace("<", "").replace(">", "")
    body_text = normalize_newlines_to_br(block.get("text", ""))

    return (
        "<!-- [BLOCK] footer -->\n"
        '<table width="600" bgcolor="#333333">\n'
        "  <tr>\n"
        '    <td align="center">\n'
        f'      <a href="{logo_href}" target="_blank">\n'
        f'        <img src="{logo_src}" border="0">\n'
        "      </a><br>\n"
        f'      <font color="#FFFFFF" size="-2">{copy_text}</font>\n'
        "    </td>\n"
        "  </tr>\n"
        "</table>\n\n"
        '<table width="600" bgcolor="#FFFFFF">\n'
        "  <tr>\n"
        '    <td align="center">\n'
        '      <font size="-2">\n'
        f"        {body_text}\n"
        "      </font>\n"
        "    </td>\n"
        "  </tr>\n"
        "</table>\n"
    )


def block_to_html(block: dict) -> str:
    t = block.get("type")
    if t == "header":
        return gen_header(block)
    if t == "image":
        return gen_image(block)
    if t == "text":
        return gen_text(block)
    if t == "banners":
        return gen_banners(block)
    if t == "product":
        return gen_product(block)
    if t == "footer":
        return gen_footer(block)
    return ""


def build_full_html(blocks: list) -> str:
    body = "".join(block_to_html(b) for b in blocks)
    return "<center>\n\n" + body + "\n</center>\n"
