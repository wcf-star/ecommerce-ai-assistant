from app.db.session import Base, engine, SessionLocal
from app.models.chat import Conversation, DemoRecord, ChatProduct

DEMO = {
    "check_inventory": ("库存查询", "无线蓝牙耳机白色款剩余 128 件，预计 1～3 个工作日内发货。"),
    "get_order_status": ("订单状态查询", "订单 DEMO-20261225 已发货，商品为无线蓝牙耳机 1 件，实付 ¥199.00。"),
    "track_logistics": ("物流查询", "订单 DEMO-20261225，运单 DEMO-SF-001 已揽收，正在前往上海转运中心，预计明天送达。"),
}


def seed(session):
    for name, (title, text) in DEMO.items():
        if not session.get(DemoRecord, name):
            session.add(DemoRecord(name=name, data={"title": title, "text": text, "demo": True}))


if __name__ == "__main__":
    Base.metadata.create_all(engine, tables=[ChatProduct.__table__, Conversation.__table__, DemoRecord.__table__])
    with SessionLocal.begin() as db:
        seed(db)
