"""Reproduce the bounded R9E-1B-B workbook from the verified session snapshot."""
import csv
import json
from pathlib import Path
from tempfile import gettempdir
from zipfile import ZipFile, ZIP_DEFLATED

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
snapshot = json.loads((Path(gettempdir()) / 'r9e1bb_snapshot.json').read_text())
base = {d['doc_id']: d for d in snapshot['base']}
overlay = {d['doc_id'] for d in snapshot['dev']}
sources = [
    ('GC-BUZZ', 'All Over Clipper Haircut', 'Great Clips', 'https://www.greatclips.com/lookbook/clipper-haircut', 'Haircut description and What to tell your stylist'),
    ('GC-CREW', 'Crew Haircut', 'Great Clips', 'https://www.greatclips.com/lookbook/crew-haircut', 'What to tell your stylist; Straight Hair and Textured Hair styling examples'),
    ('GC-POMP', 'Pompadour Haircut', 'Great Clips', 'https://www.greatclips.com/lookbook/pompadour-haircut', 'Haircut description; Straight Hair; Curly Hair; What to tell your stylist'),
    ('FELLOW', 'Use Your Cowlick to Determine Your Part', 'Fellow Barber; Soren, Senior Barber', 'https://www.fellowbarber.com/blogs/read/use-your-cowlick-to-determine-your-part', 'Part placement; tools/products for an unruly cowlick; crown haircut alternatives (2022-03-07)'),
    ('WAHL', 'How to Do a Slick Back Haircut', 'Wahl USA', 'https://wahlusa.com/how-to/haircutting/mens-haircuts/slick-back', 'Steps 1-5: Grow, Cut Back and Sides, Trim Top, Neckline, Brush Back'),
    ('SALON', "Tips for Styling 3 Popular Textured Men's Styles", 'American Salon Staff', 'https://www.americansalon.com/trends/tips-styling-3-popular-textured-mens-styles', 'French Crop and Quiff sections (2021-12-02)'),
    ('AAD-CURL', '6 curly hair care tips from dermatologists', 'American Academy of Dermatology; Brooke Schleehauf, dermatologist reviewed', 'https://www.aad.org/public/everyday-care/hair-scalp-care/hair/curly-hair-care', 'Keep your hair moisturized; Detangle your hair; routine variation (updated 2022-06-29)'),
    ('AAD-TENSION', 'Hairstyles that pull can lead to hair loss', 'American Academy of Dermatology', 'https://www.aad.org/public/diseases/hair-loss/causes/hairstyles', 'Which hairstyles can lead to traction alopecia; prevent traction alopecia; painful styling'),
]
updates = [
    ('short-buzz-crew-construction', ['hair-buzz', 'hair-crew-cut'], ['GC-BUZZ','GC-CREW'], 'Great Clips distinguishes a uniform all-over clipper example from a crew example retaining finger-length top hair over clippered sides and back. Ask which construction is intended; these examples do not define every buzz or crew variant.'),
    ('short-crown-whorl-assessment', ['hair-buzz','hair-crew-cut'], ['FELLOW'], 'Fellow Barber describes either cutting the crown sufficiently close or retaining enough length to weigh it down. Regrowth can bring the tuft back in the close option. Treat these as consultation alternatives, not a universal guard setting.'),
    ('lifted-style-dry-hold-check', ['hair-classic-pompadour'], ['GC-POMP'], 'The Great Clips pompadour example needs top hair that can stand when styled and sweep backward. Its guide provides no universal minimum length. Confirm usable front/top reach and a dry styling trial before asserting immediate feasibility.'),
    ('feasibility-daily-direction-reset-and-lift', ['hair-classic-pompadour'], ['GC-POMP'], 'For its straight-hair pompadour example, Great Clips uses styling cream or mousse, a brush and directional blow-drying, then hold product. Its curly example uses curl product and a diffuser. Ask whether this routine is acceptable; do not guarantee a duration.'),
    ('classic-natural-side-part-profile', ['hair-classic-side-part'], ['FELLOW'], 'Fellow Barber advises observing natural fall and cowlick direction before placing a side part. Styling against that direction may need blow-drying and stronger hold. Local front growth can vary; the desired part is a preference, not proof of root growth direction.'),
    ('slick-back-front-to-crown-length', ['hair-classic-slick-back'], ['WAHL'], 'Wahl describes one slick-back method with retained front length, a shorter crown, blended back and backward brushing. Its six-inch starting example belongs to that method; it is not a universal minimum for every slick-back variation.'),
    ('natural-rounded-afro-perimeter-choice', ['hair-rounded-afro','hair-tapered-afro'], ['AAD-CURL'], 'For curly or coily hair care, AAD advises wet detangling with conditioner, fingers or a suitable wide-toothed comb, working in sections and avoiding dry brushing. Care should follow actual curl characteristics; an Afro label alone does not establish strand thickness or density.'),
    ('braid-individual-parting-grid', ['hair-box-braids','hair-cornrows'], ['AAD-TENSION'], 'AAD warns that repeated tension from tight braids or cornrows can cause hair loss. Painful installation is too tight and should be loosened. This supports a tension precaution, not a named braid minimum length, duration guarantee or suitability rating.'),
    ('french-crop-caesar-differentiation', ['hair-french-crop'], ['SALON'], 'American Salon describes a French-crop styling example using warmed clay on damp or dry hair for separated texture. Product use is an optional finishing technique; the crop label does not establish zero daily effort or a mandatory fade.'),
    ('lifted-quiff-construction', ['hair-textured-quiff'], ['SALON'], 'American Salon describes applying molding cream to damp hair to shape a quiff, then adding definition and separation when dry. This is a product-assisted finish example, not evidence of a fixed minimum length, required density or guaranteed hold.'),
]

wb = load_workbook(ROOT / 'docs/validation/knowledge_expansion/ke5/batch03/R9E1B_FACE_GROOMING_BATCH.xlsx')
for sheet in wb:
    if sheet.title[:2].isdigit() and sheet.max_row > 1:
        sheet.delete_rows(2, sheet.max_row - 1)

def append(sheet, values):
    headers = [c.value for c in wb[sheet][1]]
    wb[sheet].append([values.get(k) for k in headers])

claims, scopes, inventory = [], [], []
for n, (suffix, concepts, evidence, statement) in enumerate(updates, 1):
    doc_id = 'rule-hairstyle-' + suffix
    assert doc_id in base and doc_id not in overlay
    doc = base[doc_id]
    claim_ref = f'r9e1bb-{n:02d}'
    append('13_Rules', dict(collection_record_id=f'R9E1BB-{n:02d}', operation='update', existing_canonical_id=doc_id,
        record_type='rule', domain='KE6', existing_version=doc['version'], collection_status='collected', validation_status='not-run',
        effect_finding=doc['payload']['effect']+'\n\nSource-scoped practical addition: '+statement))
    scopes.append(dict(domain='KE6',sheet='13_Rules',record_class='rule',operation='update',doc_type='rule',entity_kind='hair',doc_id=doc_id))
    claims.append(dict(collection_claim_ref=claim_ref,target_doc_id=doc_id,claim_type='practical_guidance',statement=statement,support='limited',
        evidence_ids=';'.join('EV-R9E1BB-'+e for e in evidence),conditions='Conditional internal guidance for '+', '.join(concepts)+'.',
        limitations='Professional example or care guidance only. No universal length, guard, maintenance interval, density requirement, face suitability or customer eligibility.',
        uncertainty='Technique and individual response vary; confirm missing observations and routine preferences.',disposition='attach'))
    inventory.append(dict(doc_id=doc_id,canonical_targets=concepts,claim_id='draft-'+claim_ref,source_ids=evidence,statement=statement))
for n,(eid,title,publisher,url,section) in enumerate(sources,1):
    append('15_Evidence',dict(collection_record_id=f'R9E1BB-E{n:02d}',domain='KE6',evidence_id='EV-R9E1BB-'+eid,
        source_title=title,author_org=publisher,source_type='PROFESSIONAL',locator=url,accessed_section=section,
        notes_unresolved='Page accessed 2026-12-26; source-scoped paraphrase, not a universal suitability claim.'))
for name, rows in [('claims.csv',claims),('scope.csv',scopes)]:
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(OUT/'allocations.json').write_text('[]\n')
(OUT/'evidence_inventory.json').write_text(json.dumps({'sources':[dict(zip(('id','title','publisher','url','section'),s)) for s in sources],'updates':inventory},indent=2)+'\n')
p=OUT/'R9E1BB_HAIRSTYLE_UPDATES.xlsx';wb.save(p)
with ZipFile(p) as z: parts={name:z.read(name) for name in z.namelist()}
parts['xl/_rels/workbook.xml.rels']=parts['xl/_rels/workbook.xml.rels'].replace(b'Target="/xl/worksheets/',b'Target="worksheets/')
with ZipFile(p,'w',ZIP_DEFLATED) as z:
    for name,data in parts.items():z.writestr(name,data)
print(json.dumps({'updates':len(updates),'new_identities':0,'sources':len(sources),'workbook':str(p)}))
