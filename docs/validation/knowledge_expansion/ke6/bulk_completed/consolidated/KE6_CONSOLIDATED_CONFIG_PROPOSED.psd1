@{
  # KE6 consolidated 39-create operational activation proposal.
  # Decision reference is provisional until founder/steward approval is recorded.
  RegistryId = 'KE6-HAIR-STAGING'
  RegistryRevision = 3
  DecisionRef = 'DEC-046-PENDING'
  GrantId = 'KE6-HAIR-STAGING-CREATE-B3-G1'
  GrantRevision = 1
  ValidFrom = '2026-12-12T00:00:00+00:00'
  ValidUntil = '2027-01-12T00:00:00+00:00'
  RevocationRef = 'REV-KE6-HAIR-STAGING-CREATE-B3-G1'
  BaseDigest = 'e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30'

  StewardAccount = 'DESKTOP-44O4PBE\fansivibe_steward'
  WriterAccount = 'DESKTOP-44O4PBE\fansivibe_writer'
  OperatorAccounts = @('DESKTOP-44O4PBE\user')

  InstallRoot = 'C:\ProgramData\Fansivibe\KnowledgeIngestion'
  CodeRoot = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\code\backend'
  RegistryPath = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\registry\ke6_hair_staging.registry.json'
  RootPath = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\staging\root'
  ConfigPath = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\config\bootstrap.json'

  StewardRsaModulusHex = 'ba399d69cb01d7ece6b1d0646e26a8815ee9cd28238d6f90e6521a2f7fc85152372d25b50f947001460344e6e3f6de18936aa7f824d875f513665784b3e4253dcf93719c6374ddc1e8867c10e7aead7c748fe6a7010542b5e2834619c83f044b8e34d4a171ec6c9773dc9dc55481d9cdc19d8b8df9fa1c1e28c36ff147bc9b81d9b7a2545359c5394042dbec39b0f15a1e3808c7b0638b2d203dcad5d6efa6a1337fe10d0334cf2da543ef972d554842043d8315ac9de4b69f67c0a1ce5d1d36b3a78cfba1105e68a1d4e35d3c9ee080fa907ce788bf8bf979c2b0e89844b962ad173b1d1b85d96133a2c223074dd44dd120b5cf5443925e92147fe479270c540819e18fb4730a017597c7a93c5cf5734e0e7eeae021c87c16a95fd23c0e416d9b1e00a892082c2cdf43836f463b6b35f903f25f6454c54c10ed6de46634107b8b2543c0c797c036ce629d663e12d8276581f31c15a3c8c280b22a5573e08e83bc3eabbd5d73835540931630c7538b486594709a6b2e71efdefbafeac5932c1d'

  ScopeCsvPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_CONSOLIDATED_FULL_CREATE_SCOPE.csv'
  UpdateWorkbookPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_CONSOLIDATED_FULL_WORKBOOK.xlsx'
  ClaimsCsvPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_CONSOLIDATED_FULL_CLAIMS_INPUT.csv'
  CollectionWorkbookPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_FINAL_KNOWLEDGE_COLLECTION.xlsx'
  SignedRegistryPacketPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\signing\registry.packet.json'
  AllocationJsonPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_CONSOLIDATED_FULL_ALLOCATIONS.json'
  SelectionPinsPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_CONSOLIDATED_FULL_SELECTION_PINS.json'

  ScopeCsvSha256 = 'a07a99bc06fd37173f15e17ca29d2e4f168f2e494ebfaa6bd0928e6748dd8321'
  ScopeRowCount = 39
  CreateKind = $true
  InputFiles = @(
    'KE6_CONSOLIDATED_FULL_WORKBOOK.xlsx'
    'KE6_CONSOLIDATED_FULL_CLAIMS_INPUT.csv'
    'KE6_CONSOLIDATED_FULL_CREATE_SCOPE.csv'
    'KE6_CONSOLIDATED_FULL_ALLOCATIONS.json'
    'KE6_CONSOLIDATED_FULL_SELECTION_PINS.json'
  )
  InputHashes = @{
    'KE6_CONSOLIDATED_FULL_WORKBOOK.xlsx' = 'd5bbfb57be2d4ce6592c839833015c62ae7c066b2759846f1487ea6dac49c741'
    'KE6_CONSOLIDATED_FULL_CLAIMS_INPUT.csv' = '88a8a67fd59ed09c69a90dfd136b42fdff141ff9a95660b2b20e88df9a1ecd60'
    'KE6_CONSOLIDATED_FULL_CREATE_SCOPE.csv' = 'a07a99bc06fd37173f15e17ca29d2e4f168f2e494ebfaa6bd0928e6748dd8321'
    'KE6_CONSOLIDATED_FULL_ALLOCATIONS.json' = 'e4158dde6f7ea75ea033862e2d88409938c97892b52731014b2b7c69aa415a5f'
    'KE6_CONSOLIDATED_FULL_SELECTION_PINS.json' = '3fa04759ab262c81e16265e1b8789b0f7bf8cdcd3acf47b245ace79d0e541c4c'
    'KE6_FINAL_KNOWLEDGE_COLLECTION.xlsx' = 'de09e04ef1a0bffbdb7a10706fed4e73ceb3e99ff49a809d901de7e114239b1b'
  }

  PythonExe = 'C:\Program Files\Python313\python.exe'
  TaskName = 'Fansivibe Knowledge Ingestion Broker'
}
