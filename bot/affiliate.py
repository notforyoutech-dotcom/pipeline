"""Builds affiliate links from config. Never invents IDs."""


def build_link(product: dict, cfg: dict) -> str:
    program = product["program"].strip().lower()
    target = product["asin_or_url"].strip()
    aff = cfg["affiliate"]

    if program == "amazon":
        return f"https://www.amazon.com/dp/{target}?tag={aff['amazon_tag']}"

    prog = aff["programs"].get(program)
    if not prog:
        raise ValueError(f"No affiliate program '{program}' in config.yaml")
    return prog["template"].format(url=target, id=prog["id"])


def is_placeholder(cfg: dict) -> bool:
    """True while the user has not entered real affiliate IDs yet."""
    return "REPLACE" in cfg["affiliate"]["amazon_tag"]
