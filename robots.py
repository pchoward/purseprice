"""robots.txt for PursePriceBot, following RFC 9309.

* The group whose ``User-agent`` names our product token (``PursePriceBot``)
  applies; otherwise the ``*`` group. Groups that name only other agents
  (Googlebot, GPTBot, ClaudeBot...) don't apply to us.
* Paths match with ``*`` wildcards and a trailing ``$``; the longest
  matching rule wins, and Allow wins a tie.

``ai_rules`` lists the groups aimed at AI crawlers, so the retailer
inventory can show them separately from rules that apply to everyone.
"""

import re

BOT_TOKEN = "PursePriceBot"
USER_AGENT = f"{BOT_TOKEN}/1.0 (+https://purseprice.com/bot.html)"

AI_AGENTS = re.compile(
    r"claude|anthropic|gptbot|chatgpt|oai-searchbot|openai|google-extended|ccbot|perplexity|bytespider|"
    r"cohere|meta-externalagent|facebookbot|applebot-extended|amazonbot|diffbot|ai2bot|youbot|timpibot|omgili",
    re.I,
)


class Robots:
    def __init__(self, text):
        self.groups = []  # [(agents, [(allow, pattern)])]
        self.sitemaps = []
        agents, rules, in_rules = [], [], False
        for raw in (text or "").splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, value = (part.strip() for part in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                if in_rules:
                    self.groups.append((agents, rules))
                    agents, rules, in_rules = [], [], False
                agents.append(value)
            elif key in ("allow", "disallow"):
                in_rules = True
                if agents and value:
                    rules.append((key == "allow", value))
                elif agents and key == "disallow":
                    rules.append((True, ""))  # "Disallow:" with no path allows all
            elif key == "sitemap":
                self.sitemaps.append(value)
        if agents:
            self.groups.append((agents, rules))

    def _rules_for(self, token):
        token = token.lower()
        named = [r for a, r in self.groups if any(x.lower() != "*" and x.lower() in token for x in a)]
        if named:
            return [rule for r in named for rule in r]
        return [rule for a, r in self.groups if "*" in a for rule in r]

    def allowed(self, path, token=BOT_TOKEN):
        best = None  # (length, allow)
        for allow, pattern in self._rules_for(token):
            if not pattern:
                continue
            if _matches(pattern, path):
                key = (len(pattern), allow)
                if best is None or key > best:
                    best = key
        return True if best is None else best[1]

    def ai_rules(self):
        """{agent: "blocks everything" | "partial"} for AI-crawler groups."""
        out = {}
        for agents, rules in self.groups:
            for agent in agents:
                if AI_AGENTS.search(agent):
                    blocks_all = any(not allow and pattern == "/" for allow, pattern in rules)
                    out[agent] = "blocks everything" if blocks_all else "partial"
        return out


def _matches(pattern, path):
    regex = "".join(".*" if c == "*" else re.escape(c) for c in pattern.rstrip("$"))
    regex += "$" if pattern.endswith("$") else ""
    return re.match(regex, path) is not None


def path_of(url):
    m = re.match(r"https?://[^/]+(/[^#]*)?", url)
    return (m.group(1) if m and m.group(1) else "/")
