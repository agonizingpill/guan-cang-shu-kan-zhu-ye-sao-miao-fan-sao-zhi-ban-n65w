from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from domain import rescan_rechecks_service as service
from domain.rescan_rechecks_model import rescan_rechecks
from domain.rescan_rechecks_schemas import CollectRecheck, OpenRecheck, RecoverRecheck

router = APIRouter()


@router.get('/rescan_rechecks')
def list_rescan_rechecks(user=Depends(actor)):
    with transaction() as conn:
        return scan(conn, rescan_rechecks)


@router.post('/rescan_rechecks/open-recheck')
def open_recheck(data: OpenRecheck, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.open_recheck(conn, user, data)
        record(conn, user, 'rescan_rechecks.open_recheck')
        return output


@router.post('/rescan_rechecks/recover-recheck')
def recover_recheck(data: RecoverRecheck, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.recover_recheck(conn, user, data)
        record(conn, user, 'rescan_rechecks.recover_recheck')
        return output


@router.post('/rescan_rechecks/collect-recheck')
def collect_recheck(data: CollectRecheck, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.collect_recheck(conn, user, data)
        record(conn, user, 'rescan_rechecks.collect_recheck')
        return output
