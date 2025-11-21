#!/usr/bin/env python3
"""
Verification script for {{DATABASE_TYPE}} Task: {{TASK_NAME}}

验证内容：
1. 检查 {{TARGET_TABLE_NAME}} 汇总表是否已按配置的聚合逻辑写入
2. 验证业务规则：
   - {{VERIFICATION_RULE1}}
   - {{VERIFICATION_RULE2}}
3. 验证数据格式：
   - {{FORMAT_VALIDATION1}}
   - {{FORMAT_VALIDATION2}}
"""

import os
import sys
import psycopg2

# =============================================================================
# Configuration Template for 查询统计汇总入库任务 Verification
# =============================================================================

CONFIG = {
    # Database connection environment variables
    "ROOT_ENV_VAR": "{{CONN_ENV_VAR}}",

    # Database connection parameters
    "DB_CONNECTION": {
        "host_env": "{{HOST_ENV}}",
        "port_env": "{{PORT_ENV}}",
        "database_env": "{{DB_NAME_ENV}}",
        "user_env": "{{USER_ENV}}",
        "password_env": "{{PASSWORD_ENV}}",
        "default_port": 5432,
    },

    # Task artifacts to verify
    "ARTIFACTS": [
        {
            "name": "{{TASK_VERIFICATION_NAME}}",
            "type": "summary_aggregation",

            # Source and target tables
            "source_table": "{{SOURCE_TABLE_NAME}}",
            "target_table": "{{TARGET_TABLE_NAME}}",

            # Filter condition applied on source table
            "filter_condition": "{{FILTER_CONDITION}}",

            # Aggregation query used to recompute expected result from source table
            "aggregation_query": """
                SELECT
                    {{GROUP_FIELD}} AS {{TARGET_GROUP_FIELD}},
                    {{AGG_FUNC1}}({{AGG_FIELD}}) AS {{TARGET_METRIC_FIELD1}},
                    {{AGG_FUNC2}}({{AGG_FIELD}}) AS {{TARGET_METRIC_FIELD2}}
                FROM {{SOURCE_TABLE_NAME}}
                WHERE {{FILTER_CONDITION}}
                GROUP BY {{GROUP_FIELD}}
            """,

            # Schema validation for target summary table
            "schema": {
                "required_fields": [
                    "{{TARGET_GROUP_FIELD}}",
                    "{{TARGET_METRIC_FIELD1}}",
                    "{{TARGET_METRIC_FIELD2}}",
                ],
                # 期望至少存在的分组数量（可根据实际任务调整）
                "expected_min_count": {{EXPECTED_MIN_GROUPS}},
            },

            # Business logic validation (for logging / extension)
            "business_rules": {
                "{{RULE1_NAME}}": "{{RULE1_VALUE}}",  # {{RULE1_COMMENT}}
                "{{RULE2_NAME}}": "{{RULE2_VALUE}}",  # {{RULE2_COMMENT}}
                "{{RULE3_NAME}}": "{{RULE3_VALUE}}",  # {{RULE3_COMMENT}}
            },

            # Content validation strategy
            "content_checks": {
                # 基于分组键对比源表聚合结果与汇总表
                "comparison_method": "AGGREGATION_CHECK",
                # 主键字段（通常为分组字段）
                "primary_key_fields": ["{{TARGET_GROUP_FIELD}}"],
                # 是否允许多余记录
                "allow_extra_records": False,
                # 指标值允许的数值误差
                "tolerance": {{VALUE_TOLERANCE}},
            },
        }
    ],
}


def get_connection_params() -> dict:
    """Get database connection parameters from environment variables."""
    config = CONFIG["DB_CONNECTION"]
    host = os.getenv(config["host_env"], "localhost")
    port = os.getenv(config["port_env"])
    database = os.getenv(config["database_env"])
    user = os.getenv(config["user_env"])
    password = os.getenv(config["password_env"])

    missing = []
    if not host:
        missing.append(config["host_env"])
    if not port:
        missing.append(config["port_env"])
    if not database:
        missing.append(config["database_env"])
    if not user:
        missing.append(config["user_env"])
    if not password:
        missing.append(config["password_env"])

    if missing:
        print(f"❌ 缺少必须的数据库环境变量: {', '.join(missing)}")
        sys.exit(1)

    port = int(port) if port else config.get("default_port", 5432)
    return {
        "host": host,
        "port": port,
        "database": database,
        "user": user,
        "password": password,
    }


def fetch_rows_as_dicts(cur, query: str, params=None):
    """Execute query and return rows as list of dicts."""
    cur.execute(query, params or ())
    columns = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    return [dict(zip(columns, row)) for row in rows]


def verify_task_result(conn) -> bool:
    """Verify summary aggregation result by recomputing from source table."""
    artifact = CONFIG["ARTIFACTS"][0]
    schema = artifact["schema"]
    content_checks = artifact["content_checks"]

    source_table = artifact["source_table"]
    target_table = artifact["target_table"]

    required_fields = schema["required_fields"]
    pk_fields = content_checks.get("primary_key_fields", [])

    # 容差允许字符串占位符替换后为数值
    tolerance_raw = content_checks.get("tolerance", 0)
    try:
        tolerance = float(tolerance_raw)
    except Exception:
        tolerance = 0.0

    with conn.cursor() as cur:
        # ------------------------------------------------------------------
        # 1. 检查源表与汇总表是否存在
        # ------------------------------------------------------------------
        cur.execute(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = %s
            ORDER BY ordinal_position
            """,
            (source_table,),
        )
        source_columns = cur.fetchall()
        if not source_columns:
            print(f"❌ 源表 {source_table} 不存在")
            print("   提示：请先创建源表并准备好数据")
            return False

        cur.execute(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = %s
            ORDER BY ordinal_position
            """,
            (target_table,),
        )
        target_columns = cur.fetchall()
        if not target_columns:
            print(f"❌ 汇总表 {target_table} 不存在")
            print("   提示：请先根据任务描述创建汇总表结构")
            return False

        print(f"✅ 源表 {source_table} 存在")
        print(f"✅ 汇总表 {target_table} 存在")

        existing_target_fields = [col[0] for col in target_columns]
        missing_fields = [f for f in required_fields if f not in existing_target_fields]
        if missing_fields:
            print(f"❌ 汇总表缺少以下必需字段: {missing_fields}")
            print("   提示：请检查汇总表结构与 description.md 中的字段定义是否一致")
            return False

        # ------------------------------------------------------------------
        # 2. 从源表重新聚合，计算期望结果
        # ------------------------------------------------------------------
        print("\n开始从源表重新计算聚合结果...")
        expected_rows = fetch_rows_as_dicts(cur, artifact["aggregation_query"])
        expected_count = len(expected_rows)
        print(f"📊 源表聚合后分组数: {expected_count}")

        if expected_count == 0:
            print("⚠️  警告：源表聚合结果为空，请检查 FILTER_CONDITION 或源表数据是否正确")

        expected_min_count = schema.get("expected_min_count")
        if expected_min_count is not None:
            try:
                expected_min_count_int = int(expected_min_count)
                if expected_count < expected_min_count_int:
                    print(
                        f"⚠️  警告：聚合后分组数 {expected_count} 小于期望的最小分组数 {expected_min_count_int}"
                    )
            except Exception:
                # 忽略占位符未正确替换导致的转换错误
                pass

        # ------------------------------------------------------------------
        # 3. 读取汇总表当前结果
        # ------------------------------------------------------------------
        print("\n读取汇总表当前数据...")
        select_fields = ", ".join(f'"{f}"' for f in required_fields)
        query_target = f'SELECT {select_fields} FROM "{target_table}"'
        actual_rows = fetch_rows_as_dicts(cur, query_target)
        actual_count = len(actual_rows)
        print(f"📊 汇总表分组数: {actual_count}")

        if actual_count == 0:
            print("❌ 汇总表中没有任何记录")
            return False

        if expected_count != actual_count:
            print(
                f"❌ 分组数不一致：源表聚合为 {expected_count} 组，汇总表为 {actual_count} 组"
            )
            return False

        # ------------------------------------------------------------------
        # 4. 按分组键对比每个分组的指标值
        # ------------------------------------------------------------------
        if not pk_fields:
            print("⚠️  未配置 primary_key_fields，仅进行了行数校验")
            print("✅ 基础校验通过（未做逐分组比对）")
            return True

        metric_fields = [f for f in required_fields if f not in pk_fields]

        def build_index(rows):
            index = {}
            for row in rows:
                key = tuple(row.get(pk) for pk in pk_fields)
                index[key] = row
            return index

        expected_index = build_index(expected_rows)
        actual_index = build_index(actual_rows)

        for key, expected_row in expected_index.items():
            if key not in actual_index:
                print(f"❌ 汇总表缺少分组 {key}")
                return False
            actual_row = actual_index[key]
            for field in metric_fields:
                ev = expected_row.get(field)
                av = actual_row.get(field)
                try:
                    ev_f = float(ev) if ev is not None else 0.0
                    av_f = float(av) if av is not None else 0.0
                    if abs(ev_f - av_f) > tolerance:
                        print(
                            f"❌ 分组 {key} 指标字段 {field} 不一致: 期望 {ev_f}, 实际 {av_f}, 容差 {tolerance}"
                        )
                        return False
                except Exception:
                    if ev != av:
                        print(
                            f"❌ 分组 {key} 指标字段 {field} 不一致: 期望 {ev}, 实际 {av}"
                        )
                        return False

        print("\n✅ 所有分组指标比对通过，汇总表与源表聚合结果一致")
        return True


def main():
    """Main verification function."""
    print("=" * 60)
    print(f"验证任务: {CONFIG['ARTIFACTS'][0]['name']}")
    print("=" * 60)
    print("\n验证内容:")
    print("  1. 源表与汇总表结构检查")
    print("  2. 分组数量与基本合理性验证")
    print("  3. 汇总表与源表聚合结果逐分组对比")
    print("=" * 60)

    conn_params = get_connection_params()

    try:
        conn = psycopg2.connect(**conn_params)
        print("✅ 数据库连接成功\n")

        success = verify_task_result(conn)
        conn.close()

        print("\n" + "=" * 60)
        if success:
            print("🎉 任务验证: 通过 (PASS)")
            print("=" * 60)
            sys.exit(0)
        else:
            print("❌ 任务验证: 失败 (FAIL)")
            print("=" * 60)
            sys.exit(1)

    except psycopg2.Error as e:
        print(f"\n❌ 数据库错误: {e}")
        print("   提示：请确保已正确创建源表和汇总表结构")
        print("   提示：请检查数据库连接参数是否正确")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 验证过程错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
