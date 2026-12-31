"""Integrity and restore safety tests for disaster recovery."""

from app.services.disaster_recovery import DisasterRecoveryService


def _backup(service, payload, *, dependencies=None):
    return service.create_backup_manifest(
        store_id="relational",
        schema_version="2026.1",
        dependencies=dependencies or [],
        record_count=payload["rows"],
        payload_digest_input=payload,
        actor_id="op-1",
        actor_role="operator",
    )


def test_cross_store_backup_consistency_and_isolated_restore():
    svc = DisasterRecoveryService()
    relational = _backup(svc, {"rows": 100})
    evidence = svc.create_backup_manifest(
        store_id="evidence", schema_version="2026.1", dependencies=["relational"],
        record_count=25, payload_digest_input={"objects": 25},
        actor_id="op-1", actor_role="operator",
    )
    failed = svc.execute_isolated_restore(
        backup_ids=[evidence["backup_id"]], operator_id="op-1",
        operator_role="operator", approved_by="cmd-1",
    )
    assert failed["status"] == "failed"
    restored = svc.execute_isolated_restore(
        backup_ids=[relational["backup_id"], evidence["backup_id"]],
        operator_id="op-1", operator_role="operator", approved_by="cmd-1",
    )
    assert restored["status"] == "verified"


def test_backup_integrity_verification_and_corruption_rejection():
    svc = DisasterRecoveryService()
    backup = _backup(svc, {"rows": 10})
    backup_id = backup["backup_id"]

    valid = svc.verify_backup_integrity(backup_id=backup_id, payload_digest_input={"rows": 10})
    assert valid["status"] == "valid"
    assert valid["expected_checksum"] == valid["actual_checksum"]

    corrupted = svc.verify_backup_integrity(backup_id=backup_id, payload_digest_input={"rows": 99})
    assert corrupted["status"] == "corrupted"
    assert svc.get_verification_report(backup_id)["status"] == "corrupted"
    assert svc.verify_backup_integrity(backup_id="BKP-MISSING")["status"] == "missing"

    svc._manifests[backup_id].checksum = "corrupted-checksum"
    import pytest
    with pytest.raises(ValueError, match="Backup integrity validation failed"):
        svc.execute_isolated_restore(
            backup_ids=[backup_id], operator_id="op-1",
            operator_role="operator", approved_by="cmd-1",
        )
