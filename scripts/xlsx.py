"""Leitura mínima de .xlsx sem openpyxl (só valores, via XML)."""
import zipfile, xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
T = "{%s}t" % NS["m"]


def ler(caminho):
    z = zipfile.ZipFile(caminho)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            ss.append("".join(t.text or "" for t in si.iter(T)))
    nomes = [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", NS)]
    abas = {}
    for i, nome in enumerate(nomes, 1):
        linhas = []
        for r in ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml")).iter("{%s}row" % NS["m"]):
            out = []
            for c in r.findall("m:c", NS):
                v, t = c.find("m:v", NS), c.get("t")
                if t == "s" and v is not None:
                    out.append(ss[int(v.text)])
                elif t == "inlineStr":
                    out.append("".join(x.text or "" for x in c.iter(T)))
                else:
                    out.append(v.text if v is not None else "")
            linhas.append(out)
        abas[nome] = linhas
    return abas
