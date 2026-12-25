"""Put the main part of .docx/.pptx files right after the package files, as Office does.

python-docx and python-pptx write docProps/ before word/ or ppt/. File-type detection (libmagic, used by
the submission portal) then reports application/octet-stream and the upload is refused. Only the order of
the parts in the ZIP changes; every part keeps its exact bytes.

usage: python proposal/build/repack.py file.docx file.pptx ...
"""
import os
import sys
import zipfile


def rank(name):
    if name == "[Content_Types].xml":
        return 0
    if name == "_rels/.rels":
        return 1
    return 2 if name.startswith(("word/", "ppt/", "xl/")) else 3


for path in sys.argv[1:]:
    with zipfile.ZipFile(path) as z:
        parts = [(i, z.read(i)) for i in sorted(z.infolist(), key=lambda i: rank(i.filename))]
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in parts:
            z.writestr(info, data, compress_type=info.compress_type)
    os.replace(tmp, path)
