"""Read an EPUB file: the reading order, the contents list and the documents.

Only the standard library is used. EPUB 3 (nav document) and EPUB 2 (NCX) are
both read. Nothing is written back to the file.
"""
from __future__ import annotations

import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from urllib.parse import unquote

from . import dom


@dataclass
class NavItem:
    title: str
    href: str            # archive path of the target document, no fragment
    children: list[NavItem] = field(default_factory=list)


def _attr(tag_text: str, name: str) -> str:
    m = re.search(r'\b' + re.escape(name) + r'\s*=\s*"([^"]*)"', tag_text) or \
        re.search(r'\b' + re.escape(name) + r"\s*=\s*'([^']*)'", tag_text)
    return m.group(1) if m else ""


class Epub:
    def __init__(self, path):
        self.path = str(path)
        self.zip = zipfile.ZipFile(self.path)
        names = set(self.zip.namelist())
        container = self.zip.read("META-INF/container.xml").decode("utf-8", "replace")
        m = re.search(r'full-path\s*=\s*"([^"]+)"', container)
        if not m or m.group(1) not in names:
            raise ValueError(f"{self.path}: no package document in the container")
        self.opf_path = m.group(1)
        self.base = posixpath.dirname(self.opf_path)
        opf = self.zip.read(self.opf_path).decode("utf-8", "replace")

        self.title = self._meta(opf, "title")
        self.creators = self._metas(opf, "creator")
        self.language = self._meta(opf, "language")

        self.manifest: dict[str, dict[str, str]] = {}
        for item in re.findall(r"<item\b[^>]*>", opf):
            ident = _attr(item, "id")
            self.manifest[ident] = {
                "href": self._resolve(self.base, _attr(item, "href")),
                "type": _attr(item, "media-type"),
                "properties": _attr(item, "properties"),
            }
        self.spine: list[str] = []
        for ref in re.findall(r"<itemref\b[^>]*>", opf):
            item = self.manifest.get(_attr(ref, "idref"))
            if item:
                self.spine.append(item["href"])
        spine_tag = re.search(r"<spine\b[^>]*>", opf)
        self._ncx_id = _attr(spine_tag.group(0), "toc") if spine_tag else ""
        self.nav = self._read_nav()

    # ------------------------------------------------------------- helpers
    @staticmethod
    def _resolve(base: str, href: str) -> str:
        href = unquote(href.split("#", 1)[0])
        return posixpath.normpath(posixpath.join(base, href)) if href else ""

    @staticmethod
    def _metas(opf: str, name: str) -> list[str]:
        found = re.findall(r"<dc:" + name + r"\b[^>]*>(.*?)</dc:" + name + ">", opf, re.DOTALL)
        return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", f)).strip() for f in found]

    def _meta(self, opf: str, name: str) -> str:
        found = self._metas(opf, name)
        return found[0] if found else ""

    def read(self, href: str) -> str:
        return self.zip.read(href).decode("utf-8", "replace")

    def document(self, href: str) -> dom.Node:
        return dom.parse(self.read(href))

    # ----------------------------------------------------------- contents
    def _read_nav(self) -> list[NavItem]:
        for item in self.manifest.values():
            if "nav" in item["properties"].split():
                items = self._nav_from_xhtml(item["href"])
                if items:
                    return items
        ncx = self.manifest.get(self._ncx_id)
        if ncx is None:
            ncx = next((i for i in self.manifest.values()
                        if i["type"] == "application/x-dtbncx+xml"), None)
        if ncx is not None:
            return self._nav_from_ncx(ncx["href"])
        return []

    def _nav_from_xhtml(self, href: str) -> list[NavItem]:
        doc = self.document(href)
        base = posixpath.dirname(href)
        navs = doc.findall("nav")
        toc = next((n for n in navs if "toc" in n.types()), navs[0] if navs else None)
        if toc is None:
            return []
        first = toc.find("ol")

        def read_list(ol: dom.Node) -> list[NavItem]:
            out = []
            for li in ol.children:
                if not isinstance(li, dom.Node) or li.tag != "li":
                    continue
                label = next((c for c in li.children
                              if isinstance(c, dom.Node) and c.tag in ("a", "span")), None)
                if label is None:
                    continue
                title = re.sub(r"\s+", " ", label.text()).strip()
                target = self._resolve(base, label.attrs.get("href", ""))
                sub = next((c for c in li.children
                            if isinstance(c, dom.Node) and c.tag == "ol"), None)
                out.append(NavItem(title, target, read_list(sub) if sub else []))
            return out

        return read_list(first) if first else []

    def _nav_from_ncx(self, href: str) -> list[NavItem]:
        doc = self.document(href)
        base = posixpath.dirname(href)
        nav_map = doc.find("navmap")
        if nav_map is None:
            return []

        def read_points(parent: dom.Node) -> list[NavItem]:
            out = []
            for point in parent.children:
                if not isinstance(point, dom.Node) or point.tag != "navpoint":
                    continue
                label = point.find("text")
                content = next((c for c in point.children
                                if isinstance(c, dom.Node) and c.tag == "content"), None)
                title = re.sub(r"\s+", " ", label.text()).strip() if label else ""
                target = self._resolve(base, content.attrs.get("src", "")) if content else ""
                out.append(NavItem(title, target, read_points(point)))
            return out

        return read_points(nav_map)
