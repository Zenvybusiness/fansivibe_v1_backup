# KE5.2 Batch 02 Base Binding Reference

- Base manifest: `KE5_BATCH02_BASE_MANIFEST.json`
- Manifest format: `ke4.2-base-binding/1`
- Manifest digest: `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`
- Corpus full digest: `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`
- Published digest: `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083`
- Base corpus: 489 documents
- Workbook SHA-256: `c68d68b990ff8583ec0a5a1885570a4bd2ff859ab5048cf3658b48d77b248566`
- Mapping SHA-256: `aad8aec5471b3d53f10a12f6be9cde4cbb2869e066135bf62b2b5f258faf0f6c`
- Batch ID: `c68d68b990ff8583`

## Commands run

```powershell
python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/ke5/batch02/KE5_BATCH02_KNOWLEDGE_COLLECTION.xlsx --emit-base-manifest docs/validation/knowledge_expansion/ke5/batch02/KE5_BATCH02_BASE_MANIFEST.json
python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/ke5/batch02/KE5_BATCH02_KNOWLEDGE_COLLECTION.xlsx --base-manifest docs/validation/knowledge_expansion/ke5/batch02/KE5_BATCH02_BASE_MANIFEST.json --claims-csv docs/validation/knowledge_expansion/ke5/batch02/KE5_BATCH02_CLAIMS_INPUT.csv --report docs/validation/knowledge_expansion/ke5/batch02/KE5_BATCH02_IMPORTER_DRY_RUN.json
```

The workbook was copied from the KE2 master and populated with openpyxl. Only `13_Rules` and `15_Evidence` have data rows. Openpyxl writes absolute worksheet relationship targets; the workbook zip was post-processed to make `xl/_rels/workbook.xml.rels` targets relative so the importer accepts the file. Cell values were not changed by that fix.
