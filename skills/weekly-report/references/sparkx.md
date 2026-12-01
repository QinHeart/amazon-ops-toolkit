# SparkX 广告归属与效果

## 第三步　从 SparkX 查到具体活动和买家搜索词

先调用 `sparkx_get_user_authorized_context({})`，按我选定的店铺确认 `profileId`、`countryCode`、`currencyCode`、`timezone`。领星店铺 `sid` 和 SparkX `profileId` 各有用途。两边店名对不上时，用领星 `ad_auth_shops`（空参数）查同一 `sid` 对应的广告 `profile_id`，再和 SparkX 本次授权结果核对。

效果统一用 `sparkx_get_ads_perf`。必填 `profileIds:[P]`、`dateStart`、`dateEnd`、`factEntity`、`metrics`、`userContext`。`P` 是本次授权的数值型 profileId。基础指标用 `Impressions` 曝光、`Clicks` 点击、`Spend` 花费、`Sales` 广告归因销售额、`Conversions` 归因订单。日期按两期分别查。示例中的 D1 和 D2 是该期在站点当地的起止日期，格式为 YYYY-MM-DD。`page` 从 1 开始，按 `hasNextPage` 翻页。读 `data.rows`，核对 `meta.currency`。看逐日变化时在 `select` 增加 `date`。

| 要回答的问题 | `factEntity` | `select` 和使用方法 |
| --- | --- | --- |
| 这个活动给谁投，能否计入本人 | `productAd` | `campaign.campaignId_`、`productAd.asin_`。把推广 ASIN 回连到领星负责人。对涉及本人的混投活动，再看该活动内全部推广商品，核对跨人的实际花费。 |
| 哪个具体活动变化最大 | `campaign` | `campaign.campaignId_`、`campaign.campaignName_`、`campaign.campaignType_`。保留活动原名与 Amazon 活动 ID，两周均纳入，包括仅上期有花费的活动。 |
| 买家实际搜了什么，点了多少，买了本品吗 | `searchTerm` | `campaign.campaignId_`、`query_`、`matchType_`。补查 `ConversionsSameSKU` 和 `ConversionsOtherSKU` 区分本品单、其他商品单。查全体搜索词时省略 `queryType`。 |
| 广告设置的是哪个词或目标 | `target` | `p.campaignId_`、`p.target_`、`p.matchType_`。按投放类型选择 `queryType` 为 `keyword`、`product` 或 `auto`，此维度用 `p.campaignId_` 过滤活动。 |
| 花费和成交集中在哪个广告位 | `placement` | `campaign.campaignId_`、`placement.placement_`。比较搜索首页、其余搜索位置、商品页的花费、点击、订单与 ACOS，按广告类型保留实际返回的其他位置。 |

例如，已经知道 Amazon 活动 ID `C`，就用下面这次查询下钻买家搜索词。`C` 来自刚才查到的活动，`P`、`D1`、`D2` 的含义同上。

```text
sparkx_get_ads_perf({
  profileIds: [P], dateStart: D1, dateEnd: D2, factEntity: "searchTerm",
  filters: {"campaign.campaignId_": {in: [C]}},
  select: ["campaign.campaignId_", "query_", "matchType_"],
  metrics: ["Impressions", "Clicks", "Spend", "Sales", "Conversions",
            "ConversionsSameSKU", "ConversionsOtherSKU"],
  orderBy: [{field: "Spend", direction: "DESC"}], page: 1, pageSize: 100,
  userContext: "核对指定活动的买家搜索词与本品和其他商品归因"
})
```

### 把广告对应到领星负责人

SP 商品广告按推广 ASIN 对应的领星负责人归集，同活动跨人时核对各负责人名下推广商品的花费合计，以唯一最高者归属并标记混投。SB 品牌广告、SBV 品牌视频广告可用领星 `ad_campaign_report` 补创意商品。传 `report_date:"起日 - 止日"`、领星 `ad_auth_shops` 核实的 `profile_ids:[广告店铺ID]`、`ads_type:[["sb"],["sbv"]]`、`page:1`、`length:100`、`sort_field:"spends"`、`sort_type:"desc"`，翻页取 `campaign_id` 和 `creative_asins`。按创意中已核实 ASIN 的负责人多数归属。SD 展示广告也先核对可取得的推广商品关联。名称中的 SKU 可帮助在领星查找唯一对应的商品。每个活动只计一次，平票、信息不全或归属有争议的活动单列，个人小计只纳入归属已确认的活动。共用活动的整笔花费只留在活动层。

效果报表的 `select` 或 `filters` 使用带前缀和下划线的字段，返回行使用简名，例如 `campaign.campaignId_` 返回为 `campaignId`。以活动为单位查完两期，再以活动 ID 查疑点的词、目标、广告位。在多商品广告组里，词级订单只支持该组或活动范围内的判断。把同一活动花费复制到每个 ASIN、把同一组搜索词复制到每个产品，都会造成重复归因。

活动 ACOS 用 `Spend ÷ Sales`，广告转化率用 `Conversions ÷ Clicks`，平均点击成本 CPC 用 `Spend ÷ Clicks`。写成百分比的前两项用同一尺度，直接读取 SparkX 返回的 ACOS 百分数时不再乘 100。商品页访客与广告点击各有分母，商品转化率和广告转化率分别解释。

### 解释具体问题时再补查

- 查当前有哪些设置可能限制曝光，用 `sparkx_get_entity_metadata`。传 `profileIds:[P]`、`entity:"campaign"`、`filters:{amazonCampaignId:{in:[C]}}`、非空 `userContext`，在 `select` 明确列 `amazonCampaignId`、`campaignState`、`dailyBudget`、`biddingStrategy`。怀疑预算受限再加 `budgetUsageDateStart`、`budgetUsageDateEnd` 查预算使用与耗尽记录。托管活动按需查 `entity:"aiGroup"` 的目标和权限、`entity:"aiGroup_schedule"` 的时段设置，核对报告周内是否变过。今天的日预算只能证明当前设置。
- 查何时启停、谁改过预算，用 `sparkx_get_operation_log`。传 `profileIds:[P]`、`dateStart`、`dateEnd`、`entities:["campaign"]`、`resourceIds:[{idEntity:"campaign",ids:[C]}]` 和 `userContext`。查竞价可另查 `entities:["target"]`。保留变更时间、时区、前后值、人工或平台 AI 来源。按实际分页或截断标志核对覆盖范围。操作动机交给我补充。
- 要交叉核对本品单，可用领星 `ad_campaign_search_term_report`。传 `report_date:"起日 - 止日"`、`profile_ids:[广告店铺ID]`、`campaign_id`、`search_type:"query"`、`search_text`、`page:1`、`length:30`，读真实搜索词 `query`、`clicks`、`spends`、`orders`、`direct_orders`、`indirect_orders`，只汇总明细行。两套工具如果都只给“其他商品几单”，具体购买 ASIN 就写“未知”。需要判断同系列引流价值时，再找能对应到活动或广告组的已购商品明细，保留其实际粒度。

SparkX 官方字段说明可用于核对客户端版本差异。[效果字段与指标](https://github.com/SparkXAI/SparkXAI-MCP/blob/main/skills/sparkx-query-ads-performance/references/field-reference.md) · [操作日志参数](https://github.com/SparkXAI/SparkXAI-MCP/blob/main/skills/sparkx-query-operation-log/SKILL.md)
