"""add_social_accounts_table

Revision ID: c6bb9930fc4c
Revises: 5a637905566e
Create Date: 2025-12-07 10:44:15.149040

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'c6bb9930fc4c'
down_revision = '5a637905566e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create social_accounts table for OAuth integration."""
    op.create_table(
        'social_accounts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False),
        sa.Column('provider_user_id', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('access_token', sa.Text(), nullable=True),
        sa.Column('refresh_token', sa.Text(), nullable=True),
        sa.Column('token_expires_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['user_id'], ['users.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'provider', 'provider_user_id', name='uq_provider_user'
        )
    )
    op.create_index(
        'idx_social_accounts_user_id',
        'social_accounts',
        ['user_id'],
        unique=False
    )
    op.create_index(
        'idx_social_accounts_provider',
        'social_accounts',
        ['provider'],
        unique=False
    )


def downgrade() -> None:
    """Drop social_accounts table."""
    op.drop_index('idx_social_accounts_provider', table_name='social_accounts')
    op.drop_index('idx_social_accounts_user_id', table_name='social_accounts')
    op.drop_table('social_accounts')
