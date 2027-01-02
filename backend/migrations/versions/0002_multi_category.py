"""Products in many categories, with category-specific attributes and source records.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("products", "model_name", type_=sa.String(500))
    op.alter_column("products", "title", type_=sa.String(500))
    op.add_column(
        "products", sa.Column("category", sa.String(40), nullable=False, server_default="phones")
    )
    for name, default in (("images", "[]"), ("attributes", "{}"), ("attribute_sources", "{}")):
        op.add_column("products", sa.Column(name, JSONB, nullable=False, server_default=default))
    op.add_column("products", sa.Column("source_url", sa.Text))
    op.add_column("products", sa.Column("family", sa.String(200)))
    op.add_column("products", sa.Column("kind", sa.String(40)))
    op.alter_column("products", "source_row", nullable=True)
    op.alter_column("products", "currency", nullable=True, server_default=None)
    op.create_index("ix_products_kind", "products", ["kind"])
    op.create_index("ix_products_family", "products", ["family"])
    op.create_index("ix_products_category", "products", ["is_active", "category"])
    op.create_index("ix_products_attributes", "products", ["attributes"], postgresql_using="gin")
    op.create_table(
        "product_source_records",
        sa.Column(
            "product_id",
            sa.Integer,
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("product_type", sa.String(80)),
        sa.Column("record", JSONB, nullable=False),
        sa.Column("grouped_ids", JSONB, nullable=False, server_default="[]"),
        sa.Column(
            "imported_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )


def downgrade() -> None:
    """Only phones fit the earlier schema, so other products are removed."""
    op.drop_table("product_source_records")
    op.execute("DELETE FROM products WHERE category <> 'phones'")
    op.drop_index("ix_products_attributes", "products")
    op.drop_index("ix_products_category", "products")
    op.drop_index("ix_products_family", "products")
    op.drop_index("ix_products_kind", "products")
    op.alter_column("products", "source_row", nullable=False)
    op.alter_column("products", "currency", nullable=False, server_default="INR")
    added = "kind family source_url attribute_sources attributes images category"
    for name in added.split():
        op.drop_column("products", name)
    op.alter_column("products", "title", type_=sa.String(240))
    op.alter_column("products", "model_name", type_=sa.String(160))
