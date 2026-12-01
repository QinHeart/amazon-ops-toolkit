# 领星商品范围与经营指标

## 第一步　从领星确定这个站点上我负责哪些商品

领星每种业务功能按 `lingxing_help({query: 业务工具名})` → `lingxing_search({toolId: 业务工具名})` → `lingxing_action({toolId: 业务工具名, params: 参数})` 调用。下面是传给 `action` 的业务工具名。用 `search` 核对当前账号的参数说明，确认工具是只读的。

| 业务工具 | 传什么 | 从结果拿什么 |
| --- | --- | --- |
| `get_my_sids` | `params={}` | 按我指定的站点和店铺别名匹配。返回的 `id` 就是领星店铺 `sid`。同一国家有多家候选店且无法区分时，列出店名让我选。 |
| `erp_listing` | `sids` 传该 `sid` 的字符串，`pvi_ids` 传空字符串，`offset=0`、`length=100` 开始翻页 | 读取 `list` 中的 `principal_list[].realname` 和 `uid`，用我给的**完整姓名**确认负责人。保留 `asin`、`msku`、`local_sku`、`seller_brand` 和负责人。每页按实际返回条数递增 `offset`，累计条数与 `total` 核对。 |
| `sales_relation_tag_list` | 需要核标签时，`bindDetail` 传 `[{sid: 店铺ID字符串, relationId: 卖家MSKU}]`，每批最多 100 条 | 读取每个 MSKU 的 `tagInfos[].tagName`。按团队周报范围，DE、FR 取 ROLLINGDOG 且有 `DE库存` 标签的商品，AU 取 ROLLINGDOG，UK 按本人归属。 |

初次可以把指定店铺的 Listing 翻完，在本地按姓名筛，再保留本人范围。已核实 UID 时，`erp_listing` 可加 `principal_uids`，传 UID **字符串**直接查本人。重名而 UID 不同，列候选让我确认。没找到时，报出查过的店铺和匹配结果。`滚动狗停售`、`RDEU` 等负责人标记与实际运营姓名分别处理。Listing 当前显示停售的商品，核对本期是否有销售或花费，保留实际发生值。

站点与负责人是所有个人周报的共同筛选条件。其他站点从当地领星本人清单起步，额外品牌或标签条件按该站已确认的规则应用。若必需的标签暂时查不到，说明已确认的归属范围，把标签待核的商品数单列。

以 **店铺 × 子 ASIN** 去重，保留它对应的本地 SKU 和各个卖家 MSKU。例如，一次英国站个人范围查询匹配到 81 条 Listing，按子 ASIN 去重后是 56 款。本期和上期使用同一份已核实清单，覆盖零销量和回落到零的款。同一 ASIN 下混有其他负责人或期间发生交接时，核对各 MSKU 的归属和可拆指标，把无法分开的部分单列。给出“本次匹配多少条 Listing、去重后多少款、多少款归属待核”。后续用这张领星清单关联广告。

Listing 是查询时的归属。如果运营已说明本周有交接、合并或撤掉的 Listing，核对两期领星产品表现及其 `principal_names`，注明历史归属能追溯到哪一天。如果账号只能查产品表现，可以按选定店铺翻完两期资料，用 `principal_names` 精确匹配姓名，合并两期可见的子 ASIN。相应说明“范围限两期报表可见商品，零表现商品覆盖待核”。若两条路径都无法确认负责人，先列明需要核对的店铺或姓名。

## 第二步　从领星取两周的经营表现

调用 `query_product_performance_asin_lists`。本期、上期各查一次周汇总，再各查逐日明细核对访客、转化和活动前后的变化。这里的 `S` 是刚查出的领星 `sid` 字符串，`A` 是已确认的**子 ASIN 数组**，`D1`、`D2` 是本次查询的起止日期字符串，格式为 `YYYY-MM-DD`。把变量替换为真实返回值再发请求。

```text
lingxing_action({
  toolId: "query_product_performance_asin_lists",
  params: {sids: S, search_field: "asin", search_value: A, summary_field: "asin",
           start_date: D1, end_date: D2, date_type: "purchase", date_range_type: 0,
           currency_code: "USD", sort_field: "asin", sort_type: "asc", offset: 0, length: 100}
})
```

逐日请求加 `date_view_type:"day"`、`date_view_order_type:0`、`date_sort_type:"asc"`。清单长就分批，根据每批返回的 `total` 递增 `offset` 翻完。周数据按 ASIN 对账，日数据按 `asin + rdate` 对账。缺行、空值和明确返回的 0 分开记。

| 我要知道什么 | 领星字段与算法 |
| --- | --- |
| 哪款带来增长，哪款拖累销售 | 净销售额 `net_amount`，销量件数 `volume`，订单数 `order_items`。先看各款变化金额，再看百分比和销量件数，小基数单列。 |
| 少卖来自访客减少，还是进来的人买得少了 | 访客 `sessions_total`，商品订单转化率用同日期的 `order_items ÷ sessions_total`。某天访客尚未回填就把两周对应星期同时移出这项比较，并写清缺哪天。销售额和销量仍用有完整数据的全周。 |
| 商品整体依赖多少广告 | 商品广告花费 `spend`、广告归因销售额 `ad_sales_amount`、广告订单 `ad_order_quantity`。商品 ACOS＝花费÷广告归因销售额，ACoAS＝花费÷净销售额。看自然销售构成时用同一领星口径 `amount − ad_sales_amount`，占比用 `amount` 作分母。 |

汇总比率先合计分子、分母再算，分母为零写“无法计算”。销售额的环比用上期同范围净销售额作基数，上期不为正时只写变动金额。转化率从 5% 到 4% 写“下降 1 个百分点”。金额带币种。领星请求显式传 USD 对齐本模板，SparkX 用授权店铺原币。需要切站点原币时用同币种重取，或注明折算用的汇率和日期。
