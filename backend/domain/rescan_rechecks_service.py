from datetime import datetime, timezone
from hashlib import sha256
import json
from math import isclose

from fastapi import HTTPException
from sqlalchemy import select

from core.queueing import submit, view
from core.records import get, insert, need, update
from domain.rescan_slots_model import rescan_slots
from domain.rescan_rechecks_model import rescan_rechecks

# 复算只核对需求点名的两项：预计坏页数、留出偏差
RECONCILE_KEYS = ('expected_count', 'holdout_mean_poisson_deviance')
REQUIRED_RESULT_KEYS = RECONCILE_KEYS + ('input_hash',)
REQUIRED_INPUT_KEYS = ('check', 'history')
# 同一确定性输入重拟合，数值应一致；只放宽浮点末位误差
REL_TOLERANCE = 1e-9
ABS_TOLERANCE = 1e-9


def _now():
    return datetime.now(timezone.utc)


def _recheck_code(slot_code):
    return f'RV-{slot_code}'


def _find_recheck(conn, slot_code):
    query = select(rescan_rechecks).where(rescan_rechecks.c.slot == slot_code)
    row = conn.execute(query).mappings().first()
    return dict(row) if row is not None else None


def _evidence_complete(evidence):
    """旧单只有能找回完整原始依据才可复算；缺字段或哈希被改即缺证。"""
    if not isinstance(evidence, dict):
        return False, '原预测凭证缺失'
    basis_input, original = evidence.get('input'), evidence.get('result')
    if not isinstance(basis_input, dict) or not isinstance(original, dict):
        return False, '原预测依据不完整'
    if any(key not in basis_input for key in REQUIRED_INPUT_KEYS):
        return False, '原样本依据不完整'
    if any(key not in original for key in REQUIRED_RESULT_KEYS):
        return False, '原预测结果不完整'
    digest = sha256(json.dumps(basis_input, sort_keys=True).encode()).hexdigest()
    if digest != original['input_hash']:
        return False, '输入哈希与原凭证不一致'
    return True, ''


def _same_number(left, right):
    return isinstance(left, (int, float)) and isinstance(right, (int, float)) and isclose(
        float(left), float(right), rel_tol=REL_TOLERANCE, abs_tol=ABS_TOLERANCE)


def _reconcile(original, recomputed, slot_estimate):
    """哪项对不上就标哪项；预计坏页数同时与值班单落账预算对账。"""
    items = []
    for key in RECONCILE_KEYS:
        matched = _same_number(original.get(key), recomputed.get(key))
        items.append({'item': key, 'original': original.get(key),
                      'recomputed': recomputed.get(key), 'matched': matched})
    estimate_matched = _same_number(original.get('expected_count'), recomputed.get('expected_count')) \
        and _same_number(slot_estimate, original.get('expected_count'))
    items.append({'item': 'slot_estimate', 'original': slot_estimate,
                  'recomputed': original.get('expected_count'), 'matched': estimate_matched})
    mismatched = [item['item'] for item in items if not item['matched']]
    return {'items': items,
            'mismatched': mismatched,
            'verdict': '全部对上' if not mismatched else '对不上：' + '、'.join(mismatched)}


def open_recheck(conn, user, data):
    slot = get(conn, rescan_slots, data.slot, lock=True)
    existing = _find_recheck(conn, slot['code'])
    # 复算重试/恢复不重复出具核验结论：已有核验结论直接回原单
    if existing is not None:
        return existing
    complete, reason = _evidence_complete(slot.get('evidence'))
    code = _recheck_code(slot['code'])
    if not complete:
        # 旧单凭原凭证找回依据，找不齐即标缺证，不发起重拟合
        return insert(conn, rescan_rechecks, code=code, slot=slot['code'], state='缺证',
                      token=None, basis=None, original=None, recomputed=None,
                      reconciliation={'verdict': '缺证', 'reason': reason},
                      checked_by=user['sub'], opened_at=_now(), closed_at=_now())
    evidence = slot['evidence']
    basis_input, original = evidence['input'], evidence['result']
    # 复算始终使用开查时冻结的原样本依据，不重新取当前库内数据
    task = submit(user, basis_input)
    return insert(conn, rescan_rechecks, code=code, slot=slot['code'], state='复算中',
                  token=task['token'], basis=basis_input, original=original,
                  recomputed=None, reconciliation=None,
                  checked_by=user['sub'], opened_at=_now(), closed_at=None)


def recover_recheck(conn, user, data):
    """中断恢复：仍用开查时的依据重新排队，绝不换样本，也不覆盖既有结论。"""
    recheck = get(conn, rescan_rechecks, data.code, lock=True)
    if recheck['state'] != '复算中':
        return recheck
    need(recheck['basis'] is not None, '该单已无可用复算依据')
    if recheck['token']:
        try:
            task = view(user, recheck['token'])
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
        else:
            # 原任务仍在（排队/已就绪/被拒），沿用同一任务号，避免重复出结论
            if task.get('status') != 'rejected':
                return recheck
    task = submit(user, recheck['basis'])
    return update(conn, rescan_rechecks, recheck['code'], token=task['token'])


def collect_recheck(conn, user, data):
    recheck = get(conn, rescan_rechecks, data.code, lock=True)
    need(recheck['state'] == '复算中', '该单已出具结论，复算重试不重复核验')
    need(recheck['token'] == data.token, '须使用本单开查时登记的预测凭证')
    task = view(user, data.token)
    if task['status'] == 'queued':
        raise HTTPException(409, detail='复算尚未完成，请稍后再收')
    if task['status'] == 'rejected':
        raise HTTPException(409, detail='复算被拒：' + str(task.get('detail', '')) + '，可用恢复重试')
    recomputed = task['result']
    # 恢复后的任务必须仍基于冻结依据，输入哈希对不上即拒绝收单
    need(recomputed.get('input_hash') == recheck['original']['input_hash'],
         '复算输入与开查依据不一致，拒绝出具结论')
    slot = get(conn, rescan_slots, recheck['slot'])
    reconciliation = _reconcile(recheck['original'], recomputed, slot['estimate'])
    return update(conn, rescan_rechecks, recheck['code'], state='已核验', token=data.token,
                  recomputed=recomputed, reconciliation=reconciliation, closed_at=_now())
