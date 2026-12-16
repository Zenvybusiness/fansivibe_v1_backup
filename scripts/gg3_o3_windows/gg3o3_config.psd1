@{
  # KE6 bulk-update operational activation, recorded under DEC-043 (2026-12-12).
  # Public, secret-free config. No credentials or private keys.
  # Replace StewardRsaModulusHex with the steward certificate modulus before signing.
  RegistryId = 'KE6-HAIR-STAGING'
  RegistryRevision = 1
  DecisionRef = 'DEC-043'
  GrantId = 'KE6-HAIR-STAGING-G1'
  GrantRevision = 1
  ValidFrom = '2026-12-12T00:00:00Z'
  ValidUntil = '2026-12-19T00:00:00Z'
  RevocationRef = 'REV-KE6-HAIR-STAGING-G1'
  BaseDigest = 'e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30'

  # Principals (resolved to SIDs on the target host by the scripts).
  StewardAccount = 'DESKTOP-44O4PBE\fansivibe_steward'
  WriterAccount  = 'DESKTOP-44O4PBE\fansivibe_writer'
  OperatorAccounts = @('DESKTOP-44O4PBE\user')

  # Protected installed paths (absolute, local NTFS, outside repo/corpus).
  InstallRoot = 'C:\ProgramData\Fansivibe\KnowledgeIngestion'
  CodeRoot    = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\code\backend'
  RegistryPath = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\registry\ke6_hair_staging.registry.json'
  RootPath    = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\staging\root'
  ConfigPath  = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\config\bootstrap.json'

  # Public steward key material only. Set from the steward certificate by the
  # Steward wrapper, or manually before signing.
  StewardRsaModulusHex = '<PENDING_STEWARD_CERT_MODULUS_HEX>'

  # Shared prep copies are byte-identical to the pinned sources.
  ScopeCsvPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv'
  UpdateWorkbookPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_FINAL_UPDATE_ONLY.xlsx'
  ClaimsCsvPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_FINAL_CLAIMS_INPUT.csv'
  CollectionWorkbookPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_FINAL_KNOWLEDGE_COLLECTION.xlsx'
  SignedRegistryPacketPath = 'C:\ProgramData\Fansivibe\gg3o3_prep\signing\registry.packet.json'

  ScopeCsvSha256 = 'a8ea531f9788e2359dc7c00d633a237fccd2818d2c49e3784044c901420fd1b6'
  ScopeRowCount = 21
  InputFiles = @(
    'KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv'
    'KE6_FINAL_UPDATE_ONLY.xlsx'
    'KE6_FINAL_CLAIMS_INPUT.csv'
    'KE6_FINAL_KNOWLEDGE_COLLECTION.xlsx'
  )
  InputHashes = @{
    'KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv' = 'a8ea531f9788e2359dc7c00d633a237fccd2818d2c49e3784044c901420fd1b6'
    'KE6_FINAL_UPDATE_ONLY.xlsx' = 'd3bdf5a07de7499744cfa2e0ab0a2daf2f90077abebd01e98a48d6ee32b7cfc5'
    'KE6_FINAL_CLAIMS_INPUT.csv' = '97fd060c02fc079fe23106cf64fa6ff8ec1d013cf023eda535dd5c7bd6b54166'
    'KE6_FINAL_KNOWLEDGE_COLLECTION.xlsx' = 'de09e04ef1a0bffbdb7a10706fed4e73ceb3e99ff49a809d901de7e114239b1b'
  }

  # Runtime
  PythonExe = 'C:\Program Files\Python313\python.exe'
  TaskName = 'Fansivibe Knowledge Ingestion Broker'
}
