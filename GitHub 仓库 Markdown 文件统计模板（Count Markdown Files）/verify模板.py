#!/usr/bin/env python3
# =============================================================================
# GitHub 仓库 Markdown 文件统计脚本
# =============================================================================
# 使用说明：
# 1. 复制此脚本到项目根目录
# 2. 复制 `markdown_stats_config.yaml` 并修改为项目实际配置
# 3. 配置 `.env` 文件，填写 GitHub Token 和组织信息
# 4. 执行命令：`python markdown_counter.py --config markdown_stats_config.yaml`
# =============================================================================
import sys
import os
import requests
import argparse
import yaml
import csv
from typing import Dict, List, Tuple
from dotenv import load_dotenv


# ==========================
# 可配置占位符
# ==========================
CONFIG = {
    # 基础文件路径配置
    "FILE_PATHS": {
        "default_env_file": ".env",
        "default_config_file": "markdown_stats_config.yaml",
        "script_filename": "markdown_counter.py",
        "output_csv_name": "markdown_stats.csv",
    },

    # GitHub API 配置
    "GITHUB_API": {
        "api_version": "application/vnd.github.v3+json",
        "user_agent": "Markdown-Counter/1.0",
        "success_status_code": 200,
        "not_found_status_code": 404,
    },

    # 环境变量配置
    "ENV_VARS": {
        "github_token_var": "GITHUB_TOKEN",
        "github_org_var": "GITHUB_ORG",
    },

    # 编码配置
    "ENCODING": {
        "file_encoding": "utf-8",
    },

    # 配置文件必填字段
    "CONFIG_REQUIRED_FIELDS": {
        "target_repo": "target_repo",
        "target_branch": "target_branch",
    },

    # Markdown 文件扩展名
    "MARKDOWN_EXTENSIONS": [".md", ".markdown"],

    # CSV 列名
    "CSV_COLUMNS": ["文件名", "完整路径", "文件大小(字节)", "目录层级", "是否在根目录"],

    # 脚本描述
    "SCRIPT_DESC": {
        "script_description": "GitHub 仓库 Markdown 文件统计脚本",
    }
}


# ==========================
# 基础配置
# ==========================
DEFAULT_ENV_FILE = CONFIG["FILE_PATHS"]["default_env_file"]
DEFAULT_CONFIG_FILE = CONFIG["FILE_PATHS"]["default_config_file"]
GITHUB_API_VERSION = CONFIG["GITHUB_API"]["api_version"]


# ==========================
# 工具函数
# ==========================
def load_environment(env_path: str) -> Tuple[str, str]:
    """
    加载环境变量（从.env文件）
    返回：(GitHub Token, GitHub 组织名)
    """
    if not os.path.exists(env_path):
        print(f"❌ 错误：环境文件 {env_path} 不存在", file=sys.stderr)
        sys.exit(1)

    load_dotenv(env_path)
    github_token = os.getenv(CONFIG["ENV_VARS"]["github_token_var"])
    github_org = os.getenv(CONFIG["ENV_VARS"]["github_org_var"])

    if not github_token:
        print(f"❌ 错误：{env_path}文件中未配置 {CONFIG['ENV_VARS']['github_token_var']}", file=sys.stderr)
        sys.exit(1)
    if not github_org:
        print(f"❌ 错误：{env_path}文件中未配置 {CONFIG['ENV_VARS']['github_org_var']}", file=sys.stderr)
        sys.exit(1)

    return github_token, github_org


def load_project_config(config_path: str) -> Dict:
    """
    加载项目配置（从YAML文件）
    """
    if not os.path.exists(config_path):
        print(f"❌ 错误：配置文件 {config_path} 不存在", file=sys.stderr)
        sys.exit(1)

    try:
        with open(config_path, "r", encoding=CONFIG["ENCODING"]["file_encoding"]) as f:
            config = yaml.safe_load(f)
        
        # 验证配置完整性
        required_fields = [
            CONFIG["CONFIG_REQUIRED_FIELDS"]["target_repo"],
            CONFIG["CONFIG_REQUIRED_FIELDS"]["target_branch"],
        ]

        for field in required_fields:
            if field not in config:
                print(f"❌ 错误：配置文件缺少必填字段「{field}」", file=sys.stderr)
                sys.exit(1)
        
        return config

    except Exception as e:
        print(f"❌ 错误：加载配置文件失败 - {str(e)}", file=sys.stderr)
        sys.exit(1)


def get_github_headers(token: str) -> Dict[str, str]:
    """生成GitHub API请求头"""
    return {
        "Authorization": f"Bearer {token}",
        "Accept": GITHUB_API_VERSION,
        "User-Agent": CONFIG["GITHUB_API"]["user_agent"]
    }


def get_repository_tree(
    headers: Dict[str, str],
    org: str,
    repo: str,
    branch: str
) -> List[Dict]:
    """
    获取仓库的完整文件树（递归）
    返回：文件列表，每个文件包含 path, size, type 等信息
    """
    # 首先获取分支的commit SHA
    branch_api_url = f"https://api.github.com/repos/{org}/{repo}/branches/{branch}"
    try:
        response = requests.get(branch_api_url, headers=headers)
        if response.status_code != CONFIG["GITHUB_API"]["success_status_code"]:
            print(f"❌ 错误：无法获取分支信息（状态码：{response.status_code}）", file=sys.stderr)
            return []
        
        commit_sha = response.json()["commit"]["sha"]
    except Exception as e:
        print(f"❌ 错误：获取分支信息异常 - {str(e)}", file=sys.stderr)
        return []

    # 使用 Git Trees API 获取完整文件树
    tree_api_url = f"https://api.github.com/repos/{org}/{repo}/git/trees/{commit_sha}?recursive=1"
    try:
        response = requests.get(tree_api_url, headers=headers)
        if response.status_code == CONFIG["GITHUB_API"]["success_status_code"]:
            data = response.json()
            # 只返回 blob 类型（文件），过滤掉 tree 类型（目录）
            return [item for item in data.get("tree", []) if item["type"] == "blob"]
        else:
            print(f"❌ 错误：获取文件树失败（状态码：{response.status_code}）", file=sys.stderr)
            return []
    except Exception as e:
        print(f"❌ 错误：请求GitHub API异常 - {str(e)}", file=sys.stderr)
        return []


def is_markdown_file(file_path: str) -> bool:
    """判断文件是否为 Markdown 文件"""
    return any(file_path.lower().endswith(ext) for ext in CONFIG["MARKDOWN_EXTENSIONS"])


def calculate_directory_depth(file_path: str) -> int:
    """计算文件的目录层级深度"""
    if "/" not in file_path:
        return 0
    return file_path.count("/")


def is_in_root_directory(file_path: str) -> str:
    """判断文件是否在根目录"""
    return "是" if "/" not in file_path else "否"


def extract_filename(file_path: str) -> str:
    """从完整路径中提取文件名"""
    return file_path.split("/")[-1]


# ==========================
# 核心逻辑
# ==========================
def analyze_markdown_files(files: List[Dict]) -> List[Dict]:
    """
    分析 Markdown 文件列表，提取统计信息
    返回：包含统计信息的字典列表
    """
    markdown_files = []
    
    for file in files:
        file_path = file.get("path", "")
        if is_markdown_file(file_path):
            markdown_files.append({
                "文件名": extract_filename(file_path),
                "完整路径": file_path,
                "文件大小(字节)": file.get("size", 0),
                "目录层级": calculate_directory_depth(file_path),
                "是否在根目录": is_in_root_directory(file_path),
            })
    
    # 排序：先按目录层级，再按文件名
    markdown_files.sort(key=lambda x: (x["目录层级"], x["文件名"]))
    
    return markdown_files


def save_to_csv(data: List[Dict], output_path: str) -> bool:
    """
    将统计数据保存为 CSV 文件
    """
    try:
        with open(output_path, "w", encoding=CONFIG["ENCODING"]["file_encoding"], newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=CONFIG["CSV_COLUMNS"])
            writer.writeheader()
            writer.writerows(data)
        return True
    except Exception as e:
        print(f"❌ 错误：保存 CSV 文件失败 - {str(e)}", file=sys.stderr)
        return False


def run_statistics(config: Dict, github_token: str, github_org: str) -> bool:
    """
    执行完整统计流程
    返回：True（成功）/ False（失败）
    """
    # 初始化GitHub请求头
    headers = get_github_headers(github_token)
    
    # 提取配置参数
    repo = config[CONFIG["CONFIG_REQUIRED_FIELDS"]["target_repo"]]
    branch = config[CONFIG["CONFIG_REQUIRED_FIELDS"]["target_branch"]]
    output_csv = CONFIG["FILE_PATHS"]["output_csv_name"]

    print("=" * 60)
    print(f"📋 开始统计：{github_org}/{repo}@{branch}")
    print("=" * 60)

    # 步骤1：获取仓库文件树
    print(f"\n1. 📥 获取仓库文件树...")
    all_files = get_repository_tree(headers, github_org, repo, branch)
    if not all_files:
        print("❌ 错误：未能获取文件树或仓库为空", file=sys.stderr)
        return False
    print(f"✅ 成功获取文件树（共 {len(all_files)} 个文件）")

    # 步骤2：分析 Markdown 文件
    print(f"\n2. 🔍 分析 Markdown 文件...")
    markdown_data = analyze_markdown_files(all_files)
    if not markdown_data:
        print("⚠️  警告：未找到任何 Markdown 文件")
        # 即使没有找到文件，也创建空的 CSV
        markdown_data = []
    print(f"✅ 找到 {len(markdown_data)} 个 Markdown 文件")

    # 步骤3：保存为 CSV
    print(f"\n3. 💾 保存统计结果...")
    if not save_to_csv(markdown_data, output_csv):
        return False
    print(f"✅ 统计结果已保存至 {output_csv}")

    # 步骤4：输出统计摘要
    print(f"\n" + "=" * 60)
    print(f"📊 统计摘要：")
    print(f"   总文件数：{len(markdown_data)}")
    if markdown_data:
        root_files = sum(1 for f in markdown_data if f["是否在根目录"] == "是")
        avg_size = sum(f["文件大小(字节)"] for f in markdown_data) / len(markdown_data)
        max_depth = max(f["目录层级"] for f in markdown_data)
        print(f"   根目录文件数：{root_files}")
        print(f"   平均文件大小：{avg_size:.2f} 字节")
        print(f"   最大目录层级：{max_depth}")
    print("=" * 60)
    print("🎉 统计完成！")
    print("=" * 60)
    
    return True


# ==========================
# 入口函数
# ==========================
def main():
    # 解析命令行参数
    parser = argparse.ArgumentParser(description=CONFIG["SCRIPT_DESC"]["script_description"])
    parser.add_argument(
        "--config",
        type=str,
        default=DEFAULT_CONFIG_FILE,
        help=f"配置文件路径（默认：{DEFAULT_CONFIG_FILE}）"
    )
    parser.add_argument(
        "--env",
        type=str,
        default=DEFAULT_ENV_FILE,
        help=f"环境文件路径（默认：{DEFAULT_ENV_FILE}）"
    )
    args = parser.parse_args()

    # 1. 加载环境变量
    print(f"📌 加载环境变量：{args.env}")
    github_token, github_org = load_environment(args.env)

    # 2. 加载项目配置
    print(f"📌 加载项目配置：{args.config}")
    project_config = load_project_config(args.config)

    # 3. 执行核心统计逻辑
    print("\n" + "-" * 50)
    result = run_statistics(project_config, github_token, github_org)

    # 4. 根据结果退出程序
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
