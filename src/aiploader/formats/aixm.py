"""AIXM 5.1 documents sorted by feature, the layout of the AIXM files of
EUROCONTROL which thrust reads: a folder with one ``<Feature>.BASELINE.zip``
(``AirportHeliport.BASELINE.zip``, ``Route.BASELINE.zip``…) per type of
feature. The members of the documents are copied as they are published,
nothing in them is read or changed.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

#: the features without which thrust cannot read a folder
REQUIRED = (
    "AirportHeliport",
    "Airspace",
    "DesignatedPoint",
    "Navaid",
    "Route",
    "RouteSegment",
)

ROOT = re.compile(rb"<((?:[\w.-]+:)?)AIXMBasicMessage\b[^>]*>")
MEMBER = re.compile(
    rb"<((?:[\w.-]+:)?)hasMember\b[^>]*(?<!/)>(.*?)</\1hasMember\s*>", re.DOTALL
)
FEATURE = re.compile(rb"\s*(?:<!--.*?-->\s*)*<(?:[\w.-]+:)?(\w+)", re.DOTALL)
NAMESPACE = re.compile(rb"\s(xmlns(?::[\w.-]+)?)\s*=\s*(\"[^\"]*\"|'[^']*')")


def declarations(namespaces: dict[bytes, bytes]) -> bytes:
    return b"".join(
        b" " + name + b'="' + uri + b'"' for name, uri in namespaces.items()
    )


def sort(documents: list[bytes], folder: Path) -> dict[str, int]:
    """Write the features of the documents in ``folder``; the number of
    each. A feature published twice with the same content (an organisation
    in the files of two aerodromes) is written once."""
    # the first document gives the root; the members of a document written
    # with other prefixes carry their own declarations
    p = b""
    namespaces: dict[bytes, bytes] = {}
    features: dict[str, dict[bytes, bytes]] = {}
    for document in documents:
        root = ROOT.search(document)
        if root is None:
            raise ValueError("not an AIXM message")
        own = {name: uri[1:-1] for name, uri in NAMESPACE.findall(root[0])}
        if not namespaces:
            p, namespaces = root[1], own
        other = declarations(
            {k: v for k, v in own.items() if namespaces.get(k) != v}
        )
        found = 0
        for member in MEMBER.finditer(document, root.end()):
            found += 1
            if (feature := FEATURE.match(member[2])) is None:
                raise ValueError("a member without a feature")
            features.setdefault(feature[1].decode(), {}).setdefault(
                member[2], other
            )
        if found != len(re.findall(rb"</(?:[\w.-]+:)?hasMember\s*>", document)):
            raise ValueError("members which are not read")
    if missing := [name for name in REQUIRED if name not in features]:
        raise ValueError(f"no {', '.join(missing)}")
    folder.mkdir(parents=True, exist_ok=True)
    for feature_name, members in features.items():
        content = [
            b'<?xml version="1.0" encoding="UTF-8"?>\n<',
            p + b"AIXMBasicMessage" + declarations(namespaces) + b">\n",
        ]
        for member_content, other in members.items():
            content += [
                b"<" + p + b"hasMember" + other + b">",
                member_content,
                b"</" + p + b"hasMember>\n",
            ]
        content.append(b"</" + p + b"AIXMBasicMessage>\n")
        with zipfile.ZipFile(
            folder / f"{feature_name}.BASELINE.zip", "w", zipfile.ZIP_DEFLATED
        ) as archive:
            archive.writestr(f"{feature_name}.BASELINE", b"".join(content))
    return {name: len(members) for name, members in sorted(features.items())}
