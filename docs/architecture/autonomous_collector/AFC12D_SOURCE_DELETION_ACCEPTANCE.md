# AFC-12D — Source Deletion Acceptance

**Date:** 2026-12-31

- Reuses verified `AFC-11G` / `AFC-12A` `revoke_and_delete_source_data()` (`campaigns_cancelled`, `jobs_cancelled`, immediate `rights_check_required` withdrawal, source-specific delete, independent retailer preservation, minimal `_record_audit()` trail).
- Historical DB backups retain deleted data until rotated; replay active revocations on restore.
