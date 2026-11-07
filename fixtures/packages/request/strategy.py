"""Input strategy for the request behaviour oracle (fixture code — trusted).

Generates HTTP request option sets against the runner's local fixture server:
routes (echo / redirects / status codes / gzip), methods, query params drawn
from an encoding-hostile pool (spaces, '+', unicode, '&=?#', arrays — the exact
class where query-string implementations diverge), redirect and gzip toggles.

Deterministic: derandomize=True, database=None.
"""

from __future__ import annotations

import hypothesis.strategies as st

ROUTES = ["/echo", "/echo", "/redirect/1", "/redirect/2", "/missing", "/status/500", "/gzip"]
METHODS = ["GET", "POST"]
PARAM_KEYS = ["a", "key with space", "q", "sym"]
PARAM_VALUES = ["1", "a b", "1+2", "héllo", "x&y=?z", "50%", "()", "wörk"]
HEADER_VALUES = [None, "one", "tw o"]


def _params() -> st.SearchStrategy[dict]:
    return st.dictionaries(
        st.sampled_from(PARAM_KEYS),
        st.one_of(st.sampled_from(PARAM_VALUES), st.lists(st.sampled_from(PARAM_VALUES), min_size=2, max_size=2)),
        max_size=3,
    )


def build_strategy() -> st.SearchStrategy[dict]:
    return st.builds(
        lambda route, method, params, follow, gzip, header: {
            "route": route,
            "method": method,
            "params": params,
            "followRedirect": follow,
            "gzip": gzip,
            "header": header,
        },
        st.sampled_from(ROUTES),
        st.sampled_from(METHODS),
        _params(),
        st.booleans(),
        st.booleans(),
        st.sampled_from(HEADER_VALUES),
    )
