import zipfile
import re

docx_path = 'Minor_Project_Report_ARP455_UPDATED.docx'
with zipfile.ZipFile(docx_path, 'r') as z:
    rels = z.read('word/_rels/document.xml.rels').decode('utf-8')
    doc = z.read('word/document.xml').decode('utf-8')

print("Rels matching images:")
for line in rels.split("/>"):
    if "image" in line:
        print("  ", line.strip())

for fig_name in ["Fig. 5.1", "Figure 5.1", "Fig. 5.2", "Figure 5.2"]:
    matches = [m.start() for m in re.finditer(re.escape(fig_name), doc)]
    print(f"\nMatches for '{fig_name}': {matches}")
    for p in matches:
        snippet = doc[max(0, p-600):min(len(doc), p+600)]
        embeds = re.findall(r'r:embed="([^"]+)"', snippet)
        clean = re.sub(r'<[^>]+>', '', snippet)
        print(f"  At {p}: Embeds={embeds} | Snippet: {clean[:200]}...")
