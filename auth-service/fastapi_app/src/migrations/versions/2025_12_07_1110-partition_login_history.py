"""partition login history by device type

Revision ID: partition_login_001
Revises: add_device_type_001
Create Date: 2025-12-07 11:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'partition_login_001'
down_revision: Union[str, None] = 'add_device_type_001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Partition login_history table by user_device_type."""
    
    # Step 1: Rename existing table
    op.rename_table('login_history', 'login_history_old')
    
    # Step 2: Create partitioned table
    op.execute("""
        CREATE TABLE login_history (
            id UUID NOT NULL,
            user_id UUID NOT NULL,
            user_agent TEXT,
            ip_address VARCHAR(45),
            fingerprint VARCHAR(255),
            login_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            success BOOLEAN DEFAULT true,
            user_device_type VARCHAR(20) NOT NULL,
            PRIMARY KEY (id, user_device_type),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) PARTITION BY LIST (user_device_type);
    """)
    
    # Step 3: Create partitions for each device type
    op.execute("""
        CREATE TABLE login_history_web 
        PARTITION OF login_history
        FOR VALUES IN ('web');
    """)
    
    op.execute("""
        CREATE TABLE login_history_mobile 
        PARTITION OF login_history
        FOR VALUES IN ('mobile');
    """)
    
    op.execute("""
        CREATE TABLE login_history_tablet 
        PARTITION OF login_history
        FOR VALUES IN ('tablet');
    """)
    
    op.execute("""
        CREATE TABLE login_history_smart 
        PARTITION OF login_history
        FOR VALUES IN ('smart');
    """)
    
    op.execute("""
        CREATE TABLE login_history_desktop 
        PARTITION OF login_history
        FOR VALUES IN ('desktop');
    """)
    
    op.execute("""
        CREATE TABLE login_history_other 
        PARTITION OF login_history
        DEFAULT;
    """)
    
    # Step 4: Create indexes for each partition
    partitions = ['web', 'mobile', 'tablet', 'smart', 'desktop', 'other']
    for partition in partitions:
        # Index on user_id
        op.execute(f"""
            CREATE INDEX idx_login_history_{partition}_user_id 
            ON login_history_{partition}(user_id);
        """)
        
        # Index on login_at
        op.execute(f"""
            CREATE INDEX idx_login_history_{partition}_login_at 
            ON login_history_{partition}(login_at);
        """)
    
    # Step 5: Copy data from old table to partitioned table
    op.execute("""
        INSERT INTO login_history 
        SELECT * FROM login_history_old;
    """)
    
    # Step 6: Drop old table
    op.drop_table('login_history_old')


def downgrade() -> None:
    """Revert partitioning of login_history table."""
    
    # Step 1: Create non-partitioned table
    op.create_table(
        'login_history_backup',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('fingerprint', sa.String(length=255), nullable=True),
        sa.Column('login_at', sa.DateTime(), nullable=True),
        sa.Column('success', sa.Boolean(), nullable=True),
        sa.Column('user_device_type', sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(
            ['user_id'], ['users.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Step 2: Copy data from partitioned table
    op.execute("""
        INSERT INTO login_history_backup 
        SELECT * FROM login_history;
    """)
    
    # Step 3: Drop partitioned table (will drop all partitions)
    op.execute('DROP TABLE login_history CASCADE;')
    
    # Step 4: Rename backup table
    op.rename_table('login_history_backup', 'login_history')
    
    # Step 5: Recreate indexes
    op.create_index(
        'idx_login_history_user_id',
        'login_history',
        ['user_id'],
        unique=False
    )
    op.create_index(
        'idx_login_history_login_at',
        'login_history',
        ['login_at'],
        unique=False
    )
    op.create_index(
        'idx_login_history_device_type',
        'login_history',
        ['user_device_type'],
        unique=False
    )
