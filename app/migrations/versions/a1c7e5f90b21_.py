"""unique username, message.created_at

Revision ID: a1c7e5f90b21
Revises: 695928e87283
"""
from alembic import op
import sqlalchemy as sa

revision = 'a1c7e5f90b21'
down_revision = '695928e87283'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.create_unique_constraint('uq_user_username', ['username'])
    with op.batch_alter_table('message') as batch_op:
        batch_op.add_column(sa.Column('created_at', sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('message') as batch_op:
        batch_op.drop_column('created_at')
    with op.batch_alter_table('user') as batch_op:
        batch_op.drop_constraint('uq_user_username', type_='unique')
