# {{TASK_TITLE}}

## 任务描述
你需要基于 {{DATABASE_TYPE}} 数据库完成一个**查询统计并写入汇总表的任务**。  
首先从 `{{SOURCE_TABLE_NAME}}` 表中筛选出满足 `{{FILTER_CONDITION}}` 的记录，并按照 `{{GROUP_FIELD}}` 字段进行分组统计，计算 `{{AGG_FIELD}}` 的汇总指标（如总数、总和或平均值）；然后将统计结果写入到 `{{TARGET_TABLE_NAME}}` 汇总表，用于支持 {{BUSINESS_SCENARIO}} 等业务分析需求。

## 表结构说明

### {{SOURCE_TABLE_NAME}} 表

| {{COLUMN1}} | {{COLUMN2}} | {{GROUP_FIELD}} | {{AGG_FIELD}} | {{OTHER_FIELD}} |
|-------------|-------------|-----------------|---------------|-----------------|
| {{SAMPLE1_COL1}} | {{SAMPLE1_COL2}} | {{SAMPLE1_GROUP}} | {{SAMPLE1_AGG}} | {{SAMPLE1_OTHER}} |
| {{SAMPLE2_COL1}} | {{SAMPLE2_COL2}} | {{SAMPLE2_GROUP}} | {{SAMPLE2_AGG}} | {{SAMPLE2_OTHER}} |
| {{SAMPLE3_COL1}} | {{SAMPLE3_COL2}} | {{SAMPLE3_GROUP}} | {{SAMPLE3_AGG}} | {{SAMPLE3_OTHER}} |
| ... | ... | ... | ... | ... |

### {{TARGET_TABLE_NAME}} 汇总表

| {{T_COLUMN1}} | {{T_COLUMN2}} | {{T_COLUMN3}} |
|---------------|---------------|---------------|
| {{T_SAMPLE1_COL1}} | {{T_SAMPLE1_COL2}} | {{T_SAMPLE1_COL3}} |
| {{T_SAMPLE2_COL1}} | {{T_SAMPLE2_COL2}} | {{T_SAMPLE2_COL3}} |
| ... | ... | ... |

## 任务要求

### 1. 查询条件
- 仅查询满足 `{{FILTER_CONDITION}}` 的记录  
  例如：`{{FILTER_EXAMPLE}}`

### 2. 统计与写入口径
- 按 `{{GROUP_FIELD}}` 进行分组  
- 对 `{{AGG_FIELD}}` 计算：  
  - {{AGG_TYPE1}}，例如：`SUM({{AGG_FIELD}})`  
  - {{AGG_TYPE2}}，例如：`COUNT(*)`（可选）
- 将统计结果写入 `{{TARGET_TABLE_NAME}}` 表的对应字段

### 3. 核心处理步骤
1. **步骤1**：明确查询条件 `{{FILTER_CONDITION}}`
2. **步骤2**：编写分组统计并写入 `{{TARGET_TABLE_NAME}}` 的 SQL，在 {{DATABASE_TYPE}} 中执行
3. **步骤3**：根据需要，清理或覆盖 `{{TARGET_TABLE_NAME}}` 中历史数据（例如通过批次号或使用 `TRUNCATE` 等方式）
4. **步骤4**：将写入后的汇总结果与业务预期进行简单对比

## 业务规则

- **规则1**：{{BUSINESS_RULE1}}（例如：仅统计状态为“生效”的记录）
- **规则2**：{{BUSINESS_RULE2}}（例如：只统计最近 {{TIME_RANGE}} 的数据）
- **规则3**：{{BUSINESS_RULE3}}（可选）

## 操作要求

- 只允许向 `{{TARGET_TABLE_NAME}}` 写入或覆盖汇总结果，**不得对 `{{SOURCE_TABLE_NAME}}` 源表执行 UPDATE/DELETE 操作**
- 建议先在小范围（如加上 `LIMIT` 或使用临时表）验证 SQL 正确性
- 写入后的汇总表需满足基本的业务可读性要求（字段含义清晰，单位明确）

## 预期结果

执行完成后，期望达到以下效果：

- **记录筛选**：仅从 `{{SOURCE_TABLE_NAME}}` 中选取满足 `{{FILTER_CONDITION}}` 的记录
- **汇总结果入库**：`{{TARGET_TABLE_NAME}}` 中成功写入按 `{{GROUP_FIELD}}` 分组的统计数据
- **指标合理性**：统计值与业务方提供的预估范围 {{EXPECTED_RANGE_DESC}} 基本一致