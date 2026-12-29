"""从项目根目录下的 backend 运行 python -m scripts.import_operations。"""
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.knowledge import KnowledgeCategory, ManualDocument

CATEGORY = "运营策略"
GUIDES = [
    ("转化率诊断：从浏览到加购、付款",
     "https://support.google.com/analytics/answer/12924131?hl=en",
     "如何提高转化率？按同一周期、同一商品和流量来源，分别统计详情访客、加购访客、付款买家。支付转化率用付款买家数除以详情访客数。分母为零时标记无数据。不要把件数与人数混算。",
     "浏览多、加购少，先核对关键词与商品是否匹配，再测试首屏卖点。加购多、支付少，检查到手价、运费及配送承诺。直接购买可绕开加购，不能把全部付款买家都当成加购后成交。"),
    ("商品标题优化与详情页卖点文案",
     "https://help.shopify.com/en/manual/products/details/product-descriptions",
     "如何优化标题？用准确品类、关键规格和适用场景组合标题。挑选用户最关心的两项信息放在前部，删掉重复词。详情页用场景、功能、可验证参数说明购买理由。",
     "例如蓝牙耳机应分别注明单次续航、配合充电盒的总续航及测试条件。比较改版前后的搜索点击率、支付转化率及描述不符退款原因，避免只追求点击。"),
    ("新品推广：小流量投放与 A/B 测试",
     "https://support.google.com/google-ads/answer/7281575",
     "新品如何推广？先确定一个目标人群和使用场景，写出假设，例如通勤人群更关注便携性。对照组保留原主图，实验组突出便携场景，其他条件尽量一致。一次只改变一个变量。",
     "提前约定预算、观察期和主要指标。获客成本等于投放花费除以新增付费客户数。结合退款后贡献判断是否扩大投放。订单过少或两组流量结构明显不同，继续验证，不能直接宣布胜出。"),
    ("商品定价、促销折扣与利润测算",
     "https://help.shopify.com/en/manual/products/details/product-pricing/determine-pricing",
     "定价先统一规格、套装件数及优惠后的实际支付口径。结合同档付款分布、用户评价和可验证差异选测试价。高价区竞品少也可能意味着需求弱。",
     "促销前估算每单贡献：商家实际收入减去商品、包装、运费、佣金、获客和预期售后等变动成本。已从收入扣除的费用不重复扣。每单贡献为正时，用固定成本除以每单贡献并向上取整估算保本单量。"),
    ("用户分层、老客复购与召回",
     "https://help.shopify.com/en/manual/customers/customer-segmentation",
     "按首购时间、购买频次和上次购买时间区分新客、复购客与沉默客。新客提供使用指南，复购客推荐适配补充装。仅在获准触达的渠道做召回，排除已退订和售后未解决的客户。",
     "记号笔等消耗品可按历史补货间隔设计提醒。行李箱等耐用品优先提供维护与配件指南。保留未触达的对照组，比较同一观察期内再次购买的人数占比、退订率及活动成本。"),
    ("搜索流量与商品主图优化",
     "https://www.shopify.com/blog/expert-advice-improve-product-pages",
     "将搜索词按品类、功能、场景分组，对照曝光、点击、成交和退款。曝光低先检查类目与属性，曝光高但点击低再检查主图主体、规格辨识度和到手价表达。",
     "主图展示实际售卖内容，辅图解释尺寸、细节及使用场景。例如行李箱需说明尺寸是否包含轮子，配件是否随箱附送。用相同流量来源复核点击与成交，避免活动流量影响判断。"),
]


def main():
    with SessionLocal.begin() as db:
        if not db.scalar(select(KnowledgeCategory).filter_by(name=CATEGORY)):
            db.add(KnowledgeCategory(name=CATEGORY))
        for title, url, *steps in GUIDES:
            if not db.scalar(select(ManualDocument).filter_by(category=CATEGORY, title=title)):
                content = "\n".join([*steps, "运营方法整理，示例为应用建议，不代表平台规则。参考：" + url])
                db.add(ManualDocument(category=CATEGORY, title=title, content=content))


if __name__ == "__main__":
    main()
