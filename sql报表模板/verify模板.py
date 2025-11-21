#!/usr/bin/env python3
"""
Verification script for {{TARGET_DATABASE}} Task: {{TASK_NAME}}

验证内容：
1. 检查 {{TARGET_TABLE}} 表中是否存在统计结果记录
2. 验证业务规则：
   - 所有记录的 {{FIELD_1}} 必须 >= {{MIN_THRESHOLD}}
   - 所有记录的 {{FIELD_2}} 必须 > 0
   - 所有记录的 {{FIELD_3}} 必须等于 {{FIELD_1}} / {{FIELD_2}}（允许精度误差）
3. 验证数据格式：
   - 数值字段的小数精度（保留{{DECIMAL_PLACES}}位小数）
   - 字段类型和完整性
"""

import os
import sys
import {{DATABASE_DRIVER}}
import pickle

# =============================================================================
# Configuration Template for {{TASK_TYPE}} Verification
# =============================================================================

CONFIG = {
    # Database connection environment variables
    "ROOT_ENV_VAR": "{{DATABASE_CONNECTION_ENV}}",
    
    # Database connection parameters
    "DB_CONNECTION": {
        "host_env": "{{DB_HOST_ENV}}",
        "port_env": "{{DB_PORT_ENV}}", 
        "database_env": "{{DB_NAME_ENV}}",
        "user_env": "{{DB_USER_ENV}}",
        "password_env": "{{DB_PASSWORD_ENV}}",
        "default_port": {{DEFAULT_PORT}}
    },
    
    # Task artifacts to verify
    "ARTIFACTS": [
        {
            "name": "{{VERIFICATION_ARTIFACT_NAME}}",
            "type": "{{ARTIFACT_TYPE}}",
            "table": "{{TARGET_TABLE}}",
            "filter_condition": "{{FILTER_CONDITION}}",
            
            # Expected data source
            "expected_data_source": "{{EXPECTED_DATA_SOURCE}}",
            "expected_data_file": "{{EXPECTED_DATA_FILE}}",
            
            # Schema validation
            "schema": {
                "required_fields": [
                    "{{FIELD_1}}", "{{FIELD_2}}", "{{FIELD_3}}", "{{FIELD_4}}"
                ],
                "expected_count": {{EXPECTED_RECORD_COUNT}}
            },
            
            # Business logic validation
            "business_rules": {
                "{{RULE_1_NAME}}": {{RULE_1_VALUE}},  # {{RULE_1_COMMENT}}
                "{{RULE_2_NAME}}": {{RULE_2_VALUE}},  # {{RULE_2_COMMENT}}
                "{{RULE_3_NAME}}": {{RULE_3_VALUE}},  # {{RULE_3_COMMENT}}
                "{{RULE_4_NAME}}": {{RULE_4_VALUE}}  # {{RULE_4_COMMENT}}
            },
            
            # Content validation strategy
            "content_checks": {
                "comparison_method": "{{COMPARISON_METHOD}}",
                "allow_extra_records": {{ALLOW_EXTRA_RECORDS}},
                "field_type_conversion": {{FIELD_TYPE_CONVERSION}},
                "validation_rules": {
                    "{{VALIDATION_RULE_1}}": "{{VALIDATION_VALUE_1}}",
                    "{{VALIDATION_RULE_2}}": "{{VALIDATION_VALUE_2}}"
                }
            },
            
            # Source table check configuration
            "source_table": {
                "name": "{{SOURCE_TABLE}}",
                "filter_condition": "{{SOURCE_FILTER_CONDITION}}"
            }
        }
    ]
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
    if not host: missing.append(config["host_env"])
    if not port: missing.append(config["port_env"])
    if not database: missing.append(config["database_env"])
    if not user: missing.append(config["user_env"])
    if not password: missing.append(config["password_env"])
    if missing:
        print(f"❌ 缺少必须的数据库环境变量: {', '.join(missing)}")
        sys.exit(1)
    port = int(port) if port else config.get("default_port", 5432)
    return {
        "host": host,
        "port": port,
        "database": database,
        "user": user,
        "password": password
    }

def load_expected_data():
    """Load the expected data from configured source."""
    artifact = CONFIG["ARTIFACTS"][0]
    
    if artifact["expected_data_source"] == "HARDCODED":
        # For statistics tasks, we check business rules instead of exact data
        return None
    
    return None

def verify_task_result(conn, expected_data) -> bool:
    """Verify task result by comparing with expected data."""
    artifact = CONFIG["ARTIFACTS"][0]
    schema = artifact["schema"]
    business_rules = artifact["business_rules"]
    content_checks = artifact["content_checks"]
    
    with conn.cursor() as cur:
        # First, check if table exists and get its structure
        cur.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = %s 
            ORDER BY ordinal_position
        """, (artifact["table"],))
        table_columns = cur.fetchall()
        
        if not table_columns:
            print(f"❌ 表 {artifact['table']} 不存在")
            print("   提示：请先创建表结构")
            return False
        
        print(f"✅ 表 {artifact['table']} 存在，包含字段: {[col[0] for col in table_columns]}")
        
        # Check if required fields exist
        existing_fields = [col[0] for col in table_columns]
        missing_fields = [field for field in schema["required_fields"] if field not in existing_fields]
        if missing_fields:
            print(f"⚠️  警告：表缺少以下字段: {missing_fields}")
            print(f"   提示：请确保表结构包含所有必需字段")
        
        # Check if there are any records at all
        cur.execute(f'SELECT COUNT(*) FROM "{artifact["table"]}"')
        total_count = cur.fetchone()[0]
        print(f"📊 表中总记录数: {total_count}")
        
        if total_count == 0:
            # Check if source table has data
            source_config = artifact.get("source_table", {})
            if source_config:
                source_table = source_config.get("name")
                source_filter = source_config.get("filter_condition", "1=1")
                cur.execute(f"""
                    SELECT COUNT(*) FROM {source_table} 
                    WHERE {source_filter}
                """)
                source_count = cur.fetchone()[0]
                print(f"📊 源表({source_table})中符合条件的记录数: {source_count}")
                
                if source_count == 0:
                    print("   提示：源表中没有符合条件的测试数据")
                    print("   请确保已执行任务描述中的源表创建和数据插入操作")
                else:
                    print("   提示：源表有数据，但统计结果表为空")
                    print("   请检查INSERT语句是否正确执行")
            
            return False
        
        # Build query to get result records
        # Only select fields that exist in the table
        available_fields = [field for field in schema["required_fields"] if field in existing_fields]
        if not available_fields:
            print(f"❌ 表中没有找到任何必需的字段: {schema['required_fields']}")
            return False
        
        fields_str = ', '.join([f'"{field}"' for field in available_fields])
        query = f'''
            SELECT {fields_str}
            FROM "{artifact["table"]}" 
            WHERE {artifact["filter_condition"]}
            ORDER BY "{schema["required_fields"][0]}"
        '''
        
        cur.execute(query)
        actual_records = cur.fetchall()
        
        if len(actual_records) == 0:
            print(f"❌ 筛选后没有找到记录（筛选条件: {artifact['filter_condition']}）")
            print("   提示：请确保已执行数据统计和插入操作")
            return False
        
        print(f"✅ Found {len(actual_records)} records in {artifact['table']}")
        
        # Get field indices
        field_indices = {}
        for field in schema["required_fields"]:
            if field in existing_fields:
                field_indices[field] = available_fields.index(field)
        
        # Verify business rules
        {{RULE_1_NAME}} = business_rules["{{RULE_1_NAME}}"]
        {{RULE_2_NAME}} = business_rules["{{RULE_2_NAME}}"]
        {{RULE_3_NAME}} = business_rules["{{RULE_3_NAME}}"]
        precision_tolerance = business_rules.get("{{RULE_4_NAME}}", {{PRECISION_TOLERANCE}})
        
        {{FIELD_1}}_idx = field_indices["{{FIELD_1}}"]
        {{FIELD_2}}_idx = field_indices["{{FIELD_2}}"]
        {{FIELD_3}}_idx = field_indices["{{FIELD_3}}"]
        {{FIELD_4}}_idx = field_indices["{{FIELD_4}}"]
        
        print(f"\n开始验证业务规则...")
        print(f"  {{RULE_1_NAME}}: { {{RULE_1_NAME}} }")
        print(f"  {{RULE_2_NAME}}: { {{RULE_2_NAME}} }")
        
        for idx, row in enumerate(actual_records, 1):
            {{FIELD_4}}_value = row[{{FIELD_4}}_idx]
            {{FIELD_1}}_value = float(row[{{FIELD_1}}_idx])
            {{FIELD_2}}_value = int(row[{{FIELD_2}}_idx])
            {{FIELD_3}}_value = float(row[{{FIELD_3}}_idx])
            
            # Check 1: {{RULE_1_CHECK_DESCRIPTION}}
            if {{FIELD_1}}_value < {{RULE_1_NAME}}:
                print(f"❌ 业务规则违反 [记录 {idx}, {{FIELD_4}}: { {{FIELD_4}}_value }]: {{FIELD_1}} { {{FIELD_1}}_value } 小于阈值 { {{RULE_1_NAME}} }")
                return False
            
            # Check 2: {{RULE_2_CHECK_DESCRIPTION}}
            if {{FIELD_2}}_value <= 0:
                print(f"❌ 数据完整性违反 [记录 {idx}, {{FIELD_4}}: { {{FIELD_4}}_value }]: {{FIELD_2}} { {{FIELD_2}}_value } 必须大于0")
                return False
            
            # Check 3: {{RULE_3_CHECK_DESCRIPTION}}
            expected_{{FIELD_3}} = {{FIELD_1}}_value / {{FIELD_2}}_value
            {{FIELD_3}}_difference = abs({{FIELD_3}}_value - expected_{{FIELD_3}})
            if {{FIELD_3}}_difference > precision_tolerance:
                print(f"❌ 数据一致性违反 [记录 {idx}, {{FIELD_4}}: { {{FIELD_4}}_value }]:")
                print(f"   {{FIELD_3}} = { {{FIELD_3}}_value }")
                print(f"   期望值 ({{FIELD_1}} / {{FIELD_2}}) = {expected_{{FIELD_3}} }")
                print(f"   差异 = { {{FIELD_3}}_difference } (允许误差: {precision_tolerance})")
                return False
            
            # Check 4: Decimal places for {{FIELD_1}}
            {{FIELD_1}}_str = str({{FIELD_1}}_value)
            if '.' in {{FIELD_1}}_str:
                decimal_part = {{FIELD_1}}_str.split('.')[1]
                if len(decimal_part) > {{RULE_2_NAME}}:
                    print(f"⚠️  警告 [记录 {idx}, {{FIELD_4}}: { {{FIELD_4}}_value }]: {{FIELD_1}} 有超过 { {{RULE_2_NAME}} } 位小数: { {{FIELD_1}}_value }")
            
            # Check 5: Decimal places for {{FIELD_3}}
            {{FIELD_3}}_str = str({{FIELD_3}}_value)
            if '.' in {{FIELD_3}}_str:
                decimal_part = {{FIELD_3}}_str.split('.')[1]
                if len(decimal_part) > {{RULE_2_NAME}}:
                    print(f"⚠️  警告 [记录 {idx}, {{FIELD_4}}: { {{FIELD_4}}_value }]: {{FIELD_3}} 有超过 { {{RULE_2_NAME}} } 位小数: { {{FIELD_3}}_value }")
        
        # Verify all required fields are present
        for i, field in enumerate(schema["required_fields"]):
            if field not in existing_fields:
                print(f"❌ 缺少必需字段: {field}")
                return False
        
        print(f"\n✅ 所有 {len(actual_records)} 条记录通过业务规则验证")
        print(f"✅ 所有记录的 {{FIELD_1}} >= { {{RULE_1_NAME}} }")
        print(f"✅ 所有记录的 {{FIELD_2}} > 0")
        print(f"✅ 所有记录的 {{FIELD_3}} 与 {{FIELD_1}} / {{FIELD_2}} 一致（允许 {precision_tolerance} 的精度误差）")
        print(f"✅ 数据验证通过")
        
        return True

def main():
    """Main verification function."""
    print("=" * 60)
    print(f"验证任务: {CONFIG['ARTIFACTS'][0]['name']}")
    print("=" * 60)
    print("\n验证内容:")
    print("  1. 数据记录存在性检查")
    print("  2. 业务规则验证（{{RULE_1_NAME}}、{{RULE_2_NAME}}等）")
    print("  3. 数据完整性验证（字段完整性、数值范围）")
    print("  4. 数据一致性验证（{{FIELD_3}} = {{FIELD_1}} / {{FIELD_2}}）")
    print("  5. 数据格式验证（小数精度）")
    print("=" * 60)

    # Get connection parameters
    conn_params = get_connection_params()

    try:
        # Connect to database
        conn = {{DATABASE_DRIVER}}.connect(**conn_params)
        print("✅ 数据库连接成功\n")

        # Verify task result
        success = verify_task_result(conn, None)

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

    except {{DATABASE_DRIVER}}.Error as e:
        print(f"\n❌ 数据库错误: {e}")
        print("   提示：请确保已正确创建表结构")
        print("   提示：请检查数据库连接参数是否正确")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 验证过程错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()