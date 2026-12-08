"""Check all text channels, including embedded Office chart workbooks.

Office field, extension and table-style identifiers from the template are
accepted only in their declared XML fields. Binary image payloads carry
arbitrary bytes. PNG text, PDF text and metadata are inspected after decoding.
"""
import argparse
import hashlib
import struct
from collections import Counter
from html import unescape
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from veridraft.core.paper_qa import png_metadata

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
UUID_TEXT = r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b"
UUID = re.compile(UUID_TEXT, re.I)
OFFICE = {
    "fld": ("id", {"0f89c1c73dcd1040a9cf14679d8b5ddd","bb5e49a54136284d997b48e1d791ad67",
                   "5bcad085e8a68845bd4ecb4cca059fc4","c1ff6da9008f8b4892a6b652298478bf"}),
    "ext": ("uri", {"bb962c8bb14f4d97af65f5344cb8ac3e","e76ce94a603c4142b9eb6d1370010a27",
                    "d31a062a798a4329abddbba856620510","5d1e9a7051ce4b249e2e51d55e0fa511"}),
    "tableStyleId": ("text", {"5c22544a7ee64342b04885bdc9fd1c3a"}),
    "tblStyleLst": ("def", {"5c22544a7ee64342b04885bdc9fd1c3a"}),
}


def check_xml(text, where):
    allowed = Counter()
    root = ET.fromstring(text)
    for node in root.iter():
        name = node.tag.rsplit("}",1)[-1]
        if name not in OFFICE or not node.tag.startswith("{http://schemas.openxmlformats.org/"):
            continue
        key, catalog = OFFICE[name]
        value = (node.text if key == "text" else node.get(key)) or ""
        identifier = value.strip("{}")
        if value == "{"+identifier+"}" and identifier.lower().replace("-","") in catalog:
            allowed[identifier.lower()] += 1
    observed = Counter(value.lower() for value in UUID.findall(unescape(text)))
    if observed != allowed:
        raise ValueError(f"unexpected UUID in {where}")
    combined = "".join(root.itertext())
    if EMAIL.search(combined):
        raise ValueError(f"email address in {where}")
    return observed.total()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path,nargs="?",default=Path(__file__).resolve().parents[1])
    root=ap.parse_args().root.resolve()
    patterns=[re.compile(s) for s in json.loads((root/"guide-spec.json").read_text())["forbid_patterns"]]
    counts=Counter()
    def check_text(where,text,office_xml=False):
        counts["text_channels"] += 1
        decoded=unescape(text)
        if EMAIL.search(decoded) or any(p.search(decoded) for p in patterns):
            raise ValueError(f"forbidden publication text in {where}")
        if office_xml:
            counts["office_template_guid_fields"] += check_xml(text,where)
        elif UUID.search(decoded):
            raise ValueError(f"unexpected UUID in {where}")
    def scan(where,data):
        suffix=Path(where).suffix.lower()
        if data.startswith(b"PK\x03\x04"):
            with ZipFile(BytesIO(data)) as archive:
                for item in archive.infolist():
                    counts["archive_members"] += 1
                    check_text(where,item.filename)
                    scan(where+"!"+item.filename,archive.read(item))
        elif suffix==".png":
            check_text(where,png_metadata(data))
            offset = 8
            while offset < len(data):
                length, kind = struct.unpack(">I4s", data[offset:offset+8])
                chunk = data[offset+8:offset+8+length]
                offset += 12+length
                if kind in (b"IHDR", b"IDAT", b"IEND"):
                    continue
                content = chunk.decode("utf8", errors="replace")
                if kind == b"caBX" and hashlib.sha256(data).hexdigest() == "2a9a385f336d35bff74f9bf1cc9bef7f82e1082a55a3acf320e3050b256d6350":
                    # The verified illustration contains its signed C2PA manifest URN.
                    content = re.sub(r"(?<=urn:c2pa:)" + UUID_TEXT, "manifest", content, flags=re.I)
                check_text(where, content)
        elif suffix==".pdf":
            pdf=root/where
            for args in [["pdfinfo",pdf],["pdfinfo","-custom",pdf],["pdfinfo","-meta",pdf],["pdftotext",pdf,"-"]]:
                check_text(where,subprocess.check_output(args).decode("utf8"))
        else:
            # OOXML rels with a leading dot and no basename have no Path.suffix.
            is_xml=where.endswith((".xml",".rels"))
            if is_xml or suffix in {".json",".js",".css",".html",".svg",".py",".md",".tex",".sh",".txt"}:
                enc="utf-16" if data.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"
                text=data.decode(enc)
                check_text(where,text,is_xml and "!" in where)
                if suffix==".json":
                    check_text(where,json.dumps(json.loads(text),ensure_ascii=False))
    tracked=subprocess.check_output(["git","--no-optional-locks","-C",root,"ls-files","-co","--exclude-standard","-z"]).decode().strip("\0")
    for file in tracked.split("\0"):
        counts["files"] += 1
        check_text("path",file)
        scan(file,(root/file).read_bytes())
    print(json.dumps(dict(counts,forbidden_matches=0)))


if __name__=="__main__":
    main()
