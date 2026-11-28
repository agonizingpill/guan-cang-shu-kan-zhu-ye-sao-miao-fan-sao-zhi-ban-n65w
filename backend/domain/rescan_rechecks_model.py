from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, JSON, String, Table

from core.db import metadata


# 月底返扫预约复算核验：冻结开查时的预测依据，逐账对账，结论只出具一次
rescan_rechecks = Table('rescan_rechecks', metadata,
    Column('code', String(64), primary_key=True),
    Column('slot', String(64), ForeignKey('rescan_slots.code'), nullable=False, unique=True),
    Column('state', String(160), nullable=False),
    Column('token', String(64), nullable=True),
    Column('basis', JSON, nullable=True),
    Column('original', JSON, nullable=True),
    Column('recomputed', JSON, nullable=True),
    Column('reconciliation', JSON, nullable=True),
    Column('checked_by', String(64), nullable=False),
    Column('opened_at', DateTime, nullable=False),
    Column('closed_at', DateTime, nullable=True),
    CheckConstraint("state in ('复算中','已核验','缺证')"),
)
