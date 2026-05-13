"""
Web3.0 全流程演示脚本
====================

🎯 如果你只看一段话：
    这个脚本就像一个"Web3.0 导游"，带你一步步体验区块链的核心功能：
    连接网络 → 管理钱包 → 转账 → 部署和使用智能合约。
    运行这个脚本，你就能直观看到每一步在区块链上发生了什么。

🗺️ 本脚本按顺序执行 Web3.0 核心操作的完整流程：
    Step 1: 连接区块链网络  ← 类比：打开银行 APP，连上服务器
    Step 2: 账户管理        ← 类比：注册账号、查看余额
    Step 3: ETH 转账        ← 类比：给朋友转账（核心！）
    Step 4: 编译智能合约    ← 类比：写好一份"自动执行的合同"
    Step 5: 部署智能合约    ← 类比：把合同公证后生效
    Step 6: 读取合约数据    ← 类比：查看合同条款（免费）
    Step 7: 修改合约数据    ← 类比：执行合同操作（需付费）
    Step 8: 验证结果        ← 类比：确认所有操作无误

💡 整个流程的核心理解：
    在传统互联网中：你 → 注册 → 登录 → 操作（免费）
    在 Web3 世界中：  你 → 生成钱包 → 签名 → 操作（付 Gas 费）

    最大的区别：没有中心化的"服务商"，你直接和区块链交互。

运行前置条件：
    1. 安装 Python 依赖：pip install -r requirements.txt
    2. 启动 Ganache 本地测试链：ganache --wallet.deterministic true
       （Ganache 就像一个假的银行系统，专门用来练习）
    3. 确保 Ganache 在 http://127.0.0.1:8545 上运行

使用方式：
    python main.py
    或者
    python3 main.py
"""

import time

from web3 import Web3

from config import (
    get_web3_instance,
    ACCOUNT_1_ADDRESS,
    ACCOUNT_1_PRIVATE_KEY,
    ACCOUNT_2_ADDRESS,
    GANACHE_URL,
)
from account import create_new_account, get_balance, get_nonce, get_account_from_private_key
from transaction import transfer_eth
from contract import (
    install_solidity_compiler,
    compile_contract,
    deploy_contract,
    call_contract_read,
    call_contract_write,
)


def print_step(step_number, title):
    """打印步骤标题"""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print(f"║  Step {step_number}: {title:<50}║")
    print("╚" + "═" * 58 + "╝")
    print()


def print_separator():
    """打印分隔线"""
    print("-" * 60)


def main():
    """
    主流程：演示 Web3.0 的核心业务流程

    整体架构理解：
    ┌─────────────────────────────────────────────────────────┐
    │                    区块链网络（以太坊）                     │
    │                                                          │
    │   ┌──────────┐   ┌──────────┐   ┌──────────┐           │
    │   │  区块 1   │ → │  区块 2   │ → │  区块 3   │ → ...    │
    │   │ (交易列表) │   │ (交易列表) │   │ (交易列表) │           │
    │   └──────────┘   └──────────┘   └──────────┘           │
    │                                                          │
    │   ┌──────────────────────────────────────────┐          │
    │   │  状态：账户余额、合约数据、Nonce 等        │          │
    │   └──────────────────────────────────────────┘          │
    └─────────────────────────────────────────────────────────┘
                            ↕ JSON-RPC
    ┌─────────────────────────────────────────────────────────┐
    │                    我们的程序（本脚本）                     │
    │   通过 web3.py 库与区块链节点通过 RPC 协议通信             │
    └─────────────────────────────────────────────────────────┘
    """

    print("\n" + "=" * 60)
    print("       🌐 Web3.0 以太坊交互 - 全流程演示")
    print("=" * 60)
    print(f"   时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   网络: Ganache 本地测试链")
    print(f"   节点: {GANACHE_URL}")
    print("=" * 60)

    # ===========================================================
    # Step 1: 连接区块链网络
    # ===========================================================
    print_step(1, "连接区块链网络")

    web3 = get_web3_instance()

    # 检测是否连接成功
    is_connected = web3.is_connected()
    print(f"   连接状态: {'✅ 已连接' if is_connected else '❌ 连接失败'}")

    if not is_connected:
        print("\n   ⚠️  连接失败！请确保 Ganache 已启动：")
        print("   方法1: 下载 Ganache GUI - https://trufflesuite.com/ganache/")
        print("   方法2: 命令行安装 - npm install -g ganache && ganache")
        return

    # 显示网络信息
    chain_id = web3.eth.chain_id
    block_number = web3.eth.block_number
    gas_price = web3.eth.gas_price

    print(f"   Chain ID: {chain_id}")
    print(f"   当前区块高度: {block_number}")
    print(f"   当前 Gas Price: {Web3.from_wei(gas_price, 'gwei')} Gwei")
    print(f"\n   💡 说明：我们通过 HTTP RPC 协议与本地 Ganache 节点通信")
    print(f"       就像调用一个 REST API，只不过后端是区块链节点")

    # ===========================================================
    # Step 2: 账户管理
    # ===========================================================
    print_step(2, "账户管理")

    # 2.1 创建新账户
    print("── 2.1 创建新账户 ──")
    new_account = create_new_account()

    # 2.2 从私钥导入已有账户
    print("── 2.2 从私钥导入账户 ──")
    imported_account = get_account_from_private_key(ACCOUNT_1_PRIVATE_KEY)

    # 2.3 查询余额
    print("── 2.3 查询账户余额 ──")
    print("账户 1（发送方）：")
    balance_1_before = get_balance(ACCOUNT_1_ADDRESS)
    print("账户 2（接收方）：")
    balance_2_before = get_balance(ACCOUNT_2_ADDRESS)

    # 2.4 查询 Nonce
    print("── 2.4 查询 Nonce ──")
    nonce = get_nonce(ACCOUNT_1_ADDRESS)

    # ===========================================================
    # Step 3: ETH 转账
    # ===========================================================
    print_step(3, "ETH 转账（核心流程）")

    print("   📋 即将执行：从账户 1 向账户 2 转账 2 ETH")
    print()
    print("   完整流程：")
    print("   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐")
    print("   │ 1.构建交易 │ → │ 2.私钥签名 │ → │ 3.广播交易 │ → │ 4.等待确认 │")
    print("   └──────────┘   └──────────┘   └──────────┘   └──────────┘")
    print()

    # 执行转账
    receipt = transfer_eth(
        from_address=ACCOUNT_1_ADDRESS,
        to_address=ACCOUNT_2_ADDRESS,
        amount_ether=2.0,
        private_key=ACCOUNT_1_PRIVATE_KEY,
    )

    # 转账后验证余额变化
    print_separator()
    print("   📊 转账后余额验证：")
    print()
    print("   账户 1（发送方）：")
    balance_1_after = get_balance(ACCOUNT_1_ADDRESS)
    print("   账户 2（接收方）：")
    balance_2_after = get_balance(ACCOUNT_2_ADDRESS)

    print(f"   💡 账户1 减少了: {balance_1_before['ether'] - balance_1_after['ether']:.6f} ETH")
    print(f"      （2 ETH 转账 + Gas 手续费）")
    print(f"   💡 账户2 增加了: {balance_2_after['ether'] - balance_2_before['ether']:.6f} ETH")
    print()

    # ===========================================================
    # Step 4: 智能合约 - 编译
    # ===========================================================
    print_step(4, "智能合约 - 编译")

    print("   📋 智能合约就是部署在区块链上的程序")
    print("   我们将部署一个简单的「存储」合约，演示合约的完整生命周期")
    print()

    # 安装编译器
    install_solidity_compiler()

    # 编译合约
    abi, bytecode = compile_contract()

    # ===========================================================
    # Step 5: 智能合约 - 部署
    # ===========================================================
    print_step(5, "智能合约 - 部署")

    print("   📋 部署合约 = 发送一笔特殊交易（to 为空，data 是合约代码）")
    print("   部署后合约获得一个唯一地址，任何人都可以通过该地址调用它")
    print()

    # 部署合约，初始值设为 42
    contract_address, contract_instance = deploy_contract(abi, bytecode, initial_value=42)

    # ===========================================================
    # Step 6: 智能合约 - 读取数据（免费）
    # ===========================================================
    print_step(6, "智能合约 - 读取数据（免费调用）")

    print("   📋 读方法（view）在本地节点执行，不发交易，不消耗 Gas")
    print()

    # 读取存储值
    value = call_contract_read(contract_instance, "get")
    print(f"   验证：初始值 = {value}（部署时设置为 42）✅")
    print()

    # ===========================================================
    # Step 7: 智能合约 - 写入数据（消耗 Gas）
    # ===========================================================
    print_step(7, "智能合约 - 写入数据（消耗 Gas）")

    print("   📋 写方法需要发交易，修改链上状态，消耗 Gas")
    print("   这和 Step 3 的转账本质一样：构建→签名→广播→确认")
    print()

    # 修改存储值为 100
    call_contract_write(contract_instance, "set", 100)

    # 再次修改为 999
    call_contract_write(contract_instance, "set", 999)

    # ===========================================================
    # Step 8: 验证 - 确认所有操作结果
    # ===========================================================
    print_step(8, "验证所有操作结果")

    print("   📋 区块链的核心特性：所有操作结果可验证、不可篡改")
    print()

    # 验证合约最终状态
    final_value = call_contract_read(contract_instance, "get")

    print_separator()
    print()
    print("   📊 最终验证结果：")
    print(f"   └─ 合约存储值: {final_value}（经过 42 → 100 → 999）")
    print()

    # ===========================================================
    # 总结
    # ===========================================================
    print("\n" + "=" * 60)
    print("       🎉 Web3.0 全流程演示完成！")
    print("=" * 60)
    print("""
    📚 你已经掌握的核心概念：

    1. 🔗 连接网络
       - 通过 RPC（JSON-RPC）协议与区块链节点通信

    2. 🔑 账户管理
       - 私钥生成地址（不需要注册！）
       - 谁掌握私钥，谁控制资产

    3. 💸 交易流程
       - 构建 → 签名 → 广播 → 确认
       - Gas 是执行任何操作的"燃料费"

    4. 📜 智能合约
       - 合约 = 部署在链上的不可变程序
       - 读方法免费，写方法消耗 Gas
       - 合约状态所有人可验证

    5. 🏗️ 去中心化核心
       - 无需注册、无需许可
       - 所有数据公开透明
       - 不可篡改、不可审查

    🚀 下一步学习建议：
       - ERC-20 代币标准
       - ERC-721 NFT 标准
       - DeFi（去中心化金融）协议
       - 前端 DApp 开发（ethers.js + React）
    """)


if __name__ == "__main__":
    main()
