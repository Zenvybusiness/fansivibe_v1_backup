@{
  # REQUIRED explicit approved values (no invented approvals/principals)
  RegistryId = '<GG3-KE6-REGISTRY-ID>'
  RegistryRevision = 1
  DecisionRef = '<APPROVED_DECISION_REF>'
  GrantId = '<GG3-O2-GRANT-ID>'
  GrantRevision = 1
  ValidFrom = '<2026-05-15T00:00:00+03:00>'
  ValidUntil = '<2026-05-16T00:00:00+03:00>'
  RevocationRef = '<REVOCATION_REF_OR_ID>'
  BaseDigest = 'e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30' # R01 manifest digest

  # Principals (SIDs or account names resolvable on target host; scripts resolve to SIDs)
  StewardAccount = '<DOMAIN\\StewardAccountOrSid>'
  WriterAccount  = '<DOMAIN\\WriterServiceAccountOrSid>' # dedicated service user; script can create local user
  OperatorAccounts = @('<DOMAIN\\OperatorAccountOrGroupOrSid>')

  # Protected installed paths (absolute, local NTFS, outside repo/corpus)
  InstallRoot = 'C:\ProgramData\Fansivibe\KnowledgeIngestion'
  CodeRoot    = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\app'
  RegistryPath = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\registry\ke6_r01_update.registry.json'
  RootPath    = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\staging\root'
  ConfigPath  = 'C:\ProgramData\Fansivibe\KnowledgeIngestion\config\bootstrap.json' # staging only; actual bootstrap is HKLM binary+string values

  # Public steward key material only (no private key)
  StewardRsaModulusHex = '<APPROVED_RSA_MODULUS_HEX_LOWERCASE_NO_0X>'

  # Inputs
  ScopeCsvPath = '<ABSOLUTE_PATH_TO_GG3_O2_PROPOSED_KE6_UPDATE_SCOPE.csv>'
  SignedRegistryPacketPath = '<ABSOLUTE_PATH_TO_STEWARD_SIGNED_REGISTRY_PACKET_JSON>'

  # Runtime
  PythonExe = 'python'
  TaskName = 'Fansivibe Knowledge Ingestion Broker'
}
