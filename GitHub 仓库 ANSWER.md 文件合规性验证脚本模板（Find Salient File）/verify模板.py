#!/usr/bin/env python3
# =============================================================================
# ANSWER.md文件合规性验证脚本
#==============================
# 使用说明：
# 1. 复制此脚本到项目根目录
# 2. 复制 `answer_verify_config.yaml` 并修改为项目实际配置
# 3. 配置 `.env` 文件，填写 GitHub Token 和组织信息
# 4. 执行命令：`python answer_verifier.py --config answer_verify_config.yaml`
# =============================================================================
import sys
import os
import requests
import argparse
import yaml
import base64
from typing import Dict, Optional, Tuple
from dotenv import load_dotenv


# ==========================
# 可配置占位符（通过配置文件/环境变量灵活调整）
# ==========================
CONFIG = {
    # 基础文件路径配置
    "FILE_PATHS": {
        "default_env_file": ".env",               # 环境变量默认文件
        "default_config_file": "answer_verify_config.yaml",  # 配置模板默认文件
        "script_filename": "answer_verifier.py",  # 脚本自身文件名
    },

    # GitHub API 配置
    "GITHUB_API": {
        "api_version": "application/vnd.github.v3+json",  # GitHub API 版本
        "user_agent": "Answer-Verifier/1.0",              # 请求标识
        "success_status_code": 200,                       # API成功状态码
        "not_found_status_code": 404,                     # 资源不存在状态码
        "response_truncate_length": 100,                  # API错误响应截断长度
        "sha_display_length": 8,                          # 提交SHA显示长度（前N位）
    },

    # 环境变量配置
    "ENV_VARS": {
        "github_token_var": "GITHUB_TOKEN",        # GitHub令牌环境变量名
        "github_org_var": "GITHUB_ORG",            # GitHub组织环境变量名
    },

    # 编码配置
    "ENCODING": {
        "file_encoding": "utf-8",                  # 文件编码格式
        "github_file_encoding": "base64",          # GitHub文件内容编码
    },

    # 配置文件必填字段
    "CONFIG_REQUIRED_FIELDS": {
        "target_repo": "target_repo",              # 目标仓库名
        "target_branch": "target_branch",          # 目标分支
        "answer_file_path": "answer_file_path",    # ANSWER.md文件路径
        "expected_content": "expected_content",    # 预期文件内容
    },

    # 验证流程配置
    "VERIFICATION_FLOW": {
        "step_1_marker": "1",                      # 步骤1标记
        "step_2_marker": "2",                      # 步骤2标记
        "separator_length": 60,                    # 输出分隔符长度
    },

    # 脚本描述
    "SCRIPT_DESC": {
        "script_description": "ANSWER.md文件合规性验证脚本",  # 脚本功能描述
    }
}


# ==========================
# 基础配置（通用无需修改）
# ==========================
DEFAULT_ENV_FILE = CONFIG["FILE_PATHS"]["default_env_file"]
DEFAULT_CONFIG_FILE = CONFIG["FILE_PATHS"]["default_config_file"]
GITHUB_API_VERSION = CONFIG["GITHUB_API"]["api_version"]


# ==========================
# 工具函数（通用无需修改）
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
    配置文件需包含：目标仓库、分支、文件路径、预期内容等
    """
    if not os.path.exists(config_path):
        print(f"❌ 错误：配置文件 {config_path} 不存在", file=sys.stderr)
        sys.exit(1)

    try:
        with open(config_path, "r", encoding=CONFIG["ENCODING"]["file_encoding"]) as f:
            config = yaml.safe_load(f)
        
        # 验证配置完整性
        required_config_fields = [
            CONFIG["CONFIG_REQUIRED_FIELDS"]["target_repo"],
            CONFIG["CONFIG_REQUIRED_FIELDS"]["target_branch"],
            CONFIG["CONFIG_REQUIRED_FIELDS"]["answer_file_path"],
            CONFIG["CONFIG_REQUIRED_FIELDS"]["expected_content"]
        ]

        for field in required_config_fields:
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


def fetch_github_file(
    file_path: str,
    headers: Dict[str, str],
    org: str,
    repo: str,
    branch: str
) -> Optional[str]:
    """
    从GitHub仓库获取文件内容（自动解码Base64）
    返回：文件内容（字符串）或None（失败）
    """
    api_url = f"https://api.github.com/repos/{org}/{repo}/contents/{file_path}?ref={branch}"
    try:
        response = requests.get(api_url, headers=headers)
        
        if response.status_code == CONFIG["GITHUB_API"]["success_status_code"]:
            data = response.json()
            if data.get("encoding") == CONFIG["ENCODING"]["github_file_encoding"]:
                return base64.b64decode(data["content"]).decode(CONFIG["ENCODING"]["file_encoding"])
            return data.get("content", None)
        
        elif response.status_code == CONFIG["GITHUB_API"]["not_found_status_code"]:
            print(f"❌ 错误：文件 {file_path} 在 {branch} 分支不存在", file=sys.stderr)
            return None
        
        else:
            print(f"❌ 错误：获取文件失败（状态码：{response.status_code}）- {response.text[:CONFIG['GITHUB_API']['response_truncate_length']]}", file=sys.stderr)
            return None

    except Exception as e:
        print(f"❌ 错误：请求GitHub API异常 - {str(e)}", file=sys.stderr)
        return None


# ==========================
# 核心逻辑
# ==========================
def verify_answer_content(actual_content: str, expected_content: str) -> bool:
    """验证文件内容是否与预期一致"""
    actual = actual_content.strip()
    expected = expected_content.strip()
    
    if actual != expected:
        print(f"❌ 内容不匹配：", file=sys.stderr)
        print(f"   预期：{expected}", file=sys.stderr)
        print(f"   实际：{actual}", file=sys.stderr)
        return False
    return True


def run_verification(config: Dict, github_token: str, github_org: str) -> bool:
    """
    执行完整验证流程
    返回：True（验证通过）/ False（验证失败）
    """
    # 初始化GitHub请求头
    headers = get_github_headers(github_token)
    
    # 提取配置参数
    repo = config[CONFIG["CONFIG_REQUIRED_FIELDS"]["target_repo"]]
    branch = config[CONFIG["CONFIG_REQUIRED_FIELDS"]["target_branch"]]
    answer_path = config[CONFIG["CONFIG_REQUIRED_FIELDS"]["answer_file_path"]]
    expected_content = config[CONFIG["CONFIG_REQUIRED_FIELDS"]["expected_content"]]

    print("=" * CONFIG["VERIFICATION_FLOW"]["separator_length"])
    print(f"📋 开始验证：{github_org}/{repo}@{branch}")
    print(f"📄 目标文件：{answer_path}")
    print("=" * CONFIG["VERIFICATION_FLOW"]["separator_length"])


    # --------------------------
    # 步骤1：获取ANSWER.md文件内容
    # --------------------------
    print(f"\n{CONFIG['VERIFICATION_FLOW']['step_1_marker']}. 📥 获取目标文件...")
    file_content = fetch_github_file(answer_path, headers, github_org, repo, branch)
    if not file_content:
        return False
    print(f"✅ 成功获取文件（大小：{len(file_content)} 字符）")


    # --------------------------
    # 步骤2：验证文件内容
    # --------------------------
    print(f"\n{CONFIG['VERIFICATION_FLOW']['step_2_marker']}. 🔍 验证文件内容...")
    if not verify_answer_content(file_content, expected_content):
        return False
    print(f"✅ 文件内容与预期一致")


    # --------------------------
    # 验证完成
    # --------------------------
    print("\n" + "=" * CONFIG["VERIFICATION_FLOW"]["separator_length"])
    print("🎉 所有验证步骤均通过！")
    print("=" * CONFIG["VERIFICATION_FLOW"]["separator_length"])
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

    # 1. 加载环境变量（Token、组织名）
    print(f"📌 加载环境变量：{args.env}")
    github_token, github_org = load_environment(args.env)

    # 2. 加载项目配置
    print(f"📌 加载项目配置：{args.config}")
    project_config = load_project_config(args.config)

    # 3. 执行核心验证逻辑
    print("\n" + "-" * 50)
    verification_result = run_verification(project_config, github_token, github_org)

    # 4. 根据验证结果退出程序
    sys.exit(0 if verification_result else 1)


if __name__ == "__main__":
    main()