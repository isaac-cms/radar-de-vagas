"""Cria contas, acessos e candidaturas"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "contas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("senha", sa.String(length=200), nullable=False),
        sa.Column("falhas", sa.Integer(), nullable=False),
        sa.Column("bloqueada_ate", sa.DateTime(timezone=True), nullable=True),
        sa.Column("criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "acessos",
        sa.Column("codigo", sa.String(length=64), nullable=False),
        sa.Column("conta_id", sa.Integer(), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["conta_id"], ["contas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("codigo"),
    )
    op.create_index(op.f("ix_acessos_conta_id"), "acessos", ["conta_id"], unique=False)
    op.create_table(
        "candidaturas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conta_id", sa.Integer(), nullable=False),
        sa.Column("titulo", sa.String(length=300), nullable=False),
        sa.Column("link", sa.String(length=2000), nullable=True),
        sa.Column("compatibilidade", sa.Integer(), nullable=True),
        sa.Column("faltando", sa.ARRAY(sa.String(length=200)), nullable=False),
        sa.Column("situacao", sa.String(length=20), nullable=False),
        sa.Column("criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("atualizada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "situacao IN ('salva', 'enviada', 'entrevista', 'oferta', 'encerrada')", name="situacao_valida"
        ),
        sa.CheckConstraint("compatibilidade BETWEEN 0 AND 100", name="compatibilidade_valida"),
        sa.ForeignKeyConstraint(["conta_id"], ["contas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("conta_id", "link", name="uma_por_vaga"),
    )
    op.create_index(op.f("ix_candidaturas_conta_id"), "candidaturas", ["conta_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_candidaturas_conta_id"), table_name="candidaturas")
    op.drop_table("candidaturas")
    op.drop_index(op.f("ix_acessos_conta_id"), table_name="acessos")
    op.drop_table("acessos")
    op.drop_table("contas")
