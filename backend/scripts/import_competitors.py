"""把采集到的竞品 JSON + 图片导入 MySQL。

用法（在 backend/ 目录下）：
    .venv/Scripts/python.exe -m scripts.import_competitors \
        --category 无线蓝牙耳机 \
        --json "C:/.../taobao-earphones-page1-full.json" \
        --images "C:/.../output/images"
"""

import argparse
import json
import re
import shutil
from decimal import Decimal
from pathlib import Path

from sqlalchemy import delete, select

import app.models  # noqa: F401
from app.db.session import SessionLocal
from app.models import Category, CompetitorProduct, ProductReview

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STORAGE = REPO_ROOT / "storage"


def parse_sales_count(raw: str) -> int:
    """解析 '8000+人付款' / '6万+人付款' / '10万+人付款' 等为整数。"""
    if raw is None or not str(raw).strip():
        raise ValueError("付款人数为空")
    text = str(raw).strip()
    if "万" in text:
        m = re.match(r"([\d.]+)\s*万", text)
        if m:
            return int(Decimal(m.group(1)) * 10000)
        raise ValueError(f"无法解析万级付款人数: {raw!r}")
    m = re.search(r"(\d+)", text)
    if m:
        return int(m.group(1))
    raise ValueError(f"无法解析付款人数: {raw!r}")


def clean(value):
    """空字符串归一化为 None，便于入库。"""
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return value


def copy_image(images_dir: Path, item_id: str, main_image_local: str | None,
               storage: Path, category_name: str) -> str | None:
    """把主图拷到 storage/images/{品类}/ 下，返回相对 storage 的路径。"""
    basename = Path(main_image_local).name if main_image_local else None
    src = images_dir / basename if basename else None
    if src is None or not src.exists():
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            candidate = images_dir / f"{item_id}{ext}"
            if candidate.exists():
                src = candidate
                basename = candidate.name
                break
    if src is None or not src.exists():
        return None

    dest_dir = storage / "images" / category_name
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / basename
    shutil.copy2(src, dest)
    return str((Path("images") / category_name / basename).as_posix())


def get_or_create_category(session, name: str) -> Category:
    cat = session.execute(select(Category).where(Category.name == name)).scalar_one_or_none()
    if cat is None:
        cat = Category(name=name)
        session.add(cat)
        session.flush()
    return cat


def main() -> None:
    parser = argparse.ArgumentParser(description="导入竞品商品与评价")
    parser.add_argument("--category", required=True, help="品类名称，如 无线蓝牙耳机")
    parser.add_argument("--json", required=True, help="采集 JSON 路径")
    parser.add_argument("--images", required=True, help="主图目录路径")
    parser.add_argument("--storage", default=str(DEFAULT_STORAGE), help="项目 storage 目录")
    args = parser.parse_args()

    items = json.loads(Path(args.json).read_text(encoding="utf-8"))
    images_dir = Path(args.images)
    storage = Path(args.storage)

    created = updated = skipped = 0
    reviews_inserted = 0
    images_copied = 0
    errors = []

    with SessionLocal() as session:
        category = get_or_create_category(session, args.category)

        seen_ids: set[str] = set()
        for item in items:
            item_id = str(item.get("itemId") or "").strip()
            if not item_id:
                errors.append("存在缺少 itemId 的记录")
                continue
            if item_id in seen_ids:
                skipped += 1  # 同文件内重复
                continue
            seen_ids.add(item_id)

            try:
                price = Decimal(str(item["priceYuan"]))
                sales_count = parse_sales_count(item.get("salesCount"))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{item_id}: {exc}")
                continue

            existing = session.execute(
                select(CompetitorProduct).where(
                    CompetitorProduct.category_id == category.id,
                    CompetitorProduct.source_item_id == item_id,
                )
            ).scalar_one_or_none()

            main_image_local = copy_image(
                images_dir, item_id, item.get("mainImageLocal"), storage, args.category
            )
            if main_image_local:
                images_copied += 1

            if existing is not None:
                existing.rank = item.get("rank")
                existing.title = item.get("title")
                existing.sub_title = clean(item.get("subTitle"))
                existing.price_yuan = price
                existing.price_desc = clean(item.get("priceDesc"))
                existing.sales_count = sales_count
                existing.sales_count_raw = clean(item.get("salesCount"))
                existing.shop_name = clean(item.get("shopName"))
                existing.main_image_original = clean(item.get("mainImageOriginal"))
                existing.main_image_local = main_image_local or existing.main_image_local
                existing.search_card_image_url = clean(item.get("searchCardImageUrl"))
                existing.review_total = item.get("reviewTotal")
                existing.review_count_fuzzy = clean(item.get("reviewCountFuzzy"))
                existing.item_url = clean(item.get("itemUrl"))
                existing.tags = item.get("tags") or []
                updated += 1
            else:
                product = CompetitorProduct(
                    category_id=category.id,
                    source_item_id=item_id,
                    rank=item.get("rank"),
                    title=item.get("title"),
                    sub_title=clean(item.get("subTitle")),
                    price_yuan=price,
                    price_desc=clean(item.get("priceDesc")),
                    sales_count=sales_count,
                    sales_count_raw=clean(item.get("salesCount")),
                    shop_name=clean(item.get("shopName")),
                    main_image_original=clean(item.get("mainImageOriginal")),
                    main_image_local=main_image_local,
                    search_card_image_url=clean(item.get("searchCardImageUrl")),
                    review_total=item.get("reviewTotal"),
                    review_count_fuzzy=clean(item.get("reviewCountFuzzy")),
                    item_url=clean(item.get("itemUrl")),
                    tags=item.get("tags") or [],
                )
                session.add(product)
                session.flush()
                created += 1
                existing = product

            # 幂等：先清掉该商品的旧评价，再重新导入
            session.execute(delete(ProductReview).where(ProductReview.product_id == existing.id))

            for review in item.get("reviews") or []:
                session.add(ProductReview(
                    product_id=existing.id,
                    user=clean(review.get("user")),
                    review_date=clean(review.get("date")),
                    sku=clean(review.get("sku")),
                    content=clean(review.get("content")),
                    photos=review.get("photos") or [],
                    seller_reply=clean(review.get("sellerReply")),
                    append_comment=clean(review.get("appendComment")),
                ))
                reviews_inserted += 1

        session.commit()
        category_id = category.id

    print(f"品类：{args.category}（{category_id}）")
    print(f"商品：新增 {created}，更新 {updated}，跳过重复 {skipped}")
    print(f"评价：导入 {reviews_inserted} 条")
    print(f"图片：拷贝 {images_copied} 张 -> {storage / 'images' / args.category}")
    if errors:
        print(f"错误 {len(errors)} 条：")
        for e in errors[:20]:
            print(f"  - {e}")


if __name__ == "__main__":
    main()
