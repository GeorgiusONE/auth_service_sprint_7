"""add device type to login history

Revision ID: add_device_type_001
Revises: c6bb9930fc4c
Create Date: 2025-12-07 11:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_device_type_001'
down_revision: Union[str, None] = 'c6bb9930fc4c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add user_device_type column to login_history table."""
    # Add column as nullable first
    op.add_column(
        'login_history',
        sa.Column('user_device_type', sa.String(length=20), nullable=True)
    )
    
    # Fill existing records based on user_agent
    op.execute("""
        UPDATE login_history 
        SET user_device_type = CASE
            WHEN user_agent ILIKE '%mobile%' 
                OR user_agent ILIKE '%android%' 
                OR user_agent ILIKE '%iphone%' 
                THEN 'mobile'
            WHEN user_agent ILIKE '%tablet%' 
                OR user_agent ILIKE '%ipad%' 
                THEN 'tablet'
            WHEN user_agent ILIKE '%smart%' 
                OR user_agent ILIKE '%tv%' 
                THEN 'smart'
            WHEN user_agent ILIKE '%windows%' 
                OR user_agent ILIKE '%macintosh%' 
                OR user_agent ILIKE '%linux%' 
                THEN 'desktop'
            ELSE 'other'
        END
        WHERE user_device_type IS NULL;
    """)
    
    # Make column NOT NULL
    op.alter_column(
        'login_history',
        'user_device_type',
        nullable=False
    )
    
    # Create index on user_device_type
    op.create_index(
        'idx_login_history_device_type',
        'login_history',
        ['user_device_type'],
        unique=False
    )


def downgrade() -> None:
    """Remove user_device_type column from login_history table."""
    op.drop_index('idx_login_history_device_type', table_name='login_history')
    op.drop_column('login_history', 'user_device_type')
