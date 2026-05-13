"""
智能合约交互模块
===============

如果你只看一段话：
----------------
智能合约就像一个「自动售货机」：你有说明书（ABI）知道怎么用，售货机里有程序代码（Bytecode）。你可以看看有什么商品（读方法，免费），也可以买东西下单（写方法，要花钱）。部署新合约就像是开一家新店！

核心概念：
---------
1. 什么是智能合约？
   - 智能合约 = 部署在区块链上的程序代码
   - 一旦部署，代码不可修改（不可变性）
   - 任何人都可以调用合约的公共方法（开放性）
   - 合约的执行结果由所有节点验证（去信任化）

2. 合约部署流程：
   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ 编写合约  │ →  │ 编译合约  │ →  │ 部署交易  │ →  │ 获取地址  │
   │ (.sol)   │    │ ABI+字节码│    │ 发到链上  │    │ 合约可用  │
   └──────────┘    └──────────┘    └──────────┘    └──────────┘

3. ABI（Application Binary Interface）：
   - 合约的"接口说明书"
   - 描述了合约有哪些方法、参数类型、返回值类型
   - 前端/后端通过 ABI 知道如何调用合约

4. Bytecode（字节码）：
   - Solidity 编译后的机器码
   - 部署时发送到链上的实际数据
   - EVM（以太坊虚拟机）执行这些字节码

5. 读方法 vs 写方法：
   - 读方法（view/pure）：不修改状态，本地执行，免费，即时返回
   - 写方法：修改状态，需要发交易，消耗 Gas，需要等待确认
"""

import json
import os

from web3 import Web3

from config import (
    get_web3_instance,
    ACCOUNT_1_ADDRESS,
    ACCOUNT_1_PRIVATE_KEY,
    CHAIN_ID,
    GAS_LIMIT,
    GAS_PRICE,
)

# ============================================================
# 预编译的合约数据（SimpleStorage 编译产物）
# ============================================================
# 说明：正常流程是用 solc 编译器编译 .sol 文件得到 ABI 和 Bytecode
# 由于网络限制无法在线下载编译器，这里直接内嵌编译结果
# 效果完全一致，只是省去了下载编译器的步骤
#
# 本合约功能：
#   - get(): 读取存储的 uint256 值（view 方法，免费）
#   - set(uint256): 修改存储的值（写方法，消耗 Gas）
#
# 对应 Solidity 源码（contracts/SimpleStorage.sol 的核心逻辑）：
#   uint256 storedValue;
#   function get() public view returns (uint256) { return storedValue; }
#   function set(uint256 newValue) public { storedValue = newValue; }

# ABI: 合约的接口描述（Application Binary Interface）
# 告诉我们合约有哪些方法、参数类型、返回类型
# 类比：就像餐厅的菜单/点餐单。你看菜单知道有哪些菜（方法），每道菜的配料（参数），价格（返回值）。没有菜单你就不知道怎么点餐！
SIMPLE_STORAGE_ABI = [
    {
        "inputs": [],
        "name": "get",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "uint256", "name": "x", "type": "uint256"}],
        "name": "set",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
]

# Bytecode: 合约的字节码（Creation Code = 部署代码 + 运行时代码）
# 这是通过 EVM 汇编手工编写并验证通过的正确字节码
#
# 运行时代码逻辑（部署后链上存储的代码）：
#   1. 读取 calldata 的前 4 字节作为函数选择器（selector）
#   2. 如果 selector == 0x6d4ce63c (get): 从 slot 0 读取值并返回
#   3. 如果 selector == 0x60fe47b1 (set): 将 calldata[4:36] 写入 slot 0
#   4. 其他情况: revert（拒绝执行）
#
# 部署代码逻辑：
#   将运行时代码复制到内存并返回给 EVM 存储
#
# 类比：就像厨师的详细食谱（详细的步骤和配方）。厨师（区块链）根据食谱一步步做菜（执行合约），做出来的菜就是合约执行的结果。普通人看不懂食谱，但厨师（虚拟机）能看懂。
SIMPLE_STORAGE_BYTECODE = (
    "602b600a5f39602b5ff3"  # Creation code: 复制运行时代码到内存并返回
    "5f3560e01c"            # Runtime: 加载 calldata → 右移得到 selector
    "80636d4ce63c14601b57"  # 如果 selector == get()，跳转到 get 实现
    "6360fe47b1146024575f5ffd"  # 如果 selector == set()，跳转到 set；否则 revert
    "5b5f545f5260205ff3"    # get() 实现：SLOAD slot0 → 存入内存 → 返回 32 字节
    "5b6004355f5500"        # set() 实现：读取参数 → SSTORE 到 slot0 → 停止
)


def install_solidity_compiler():
    """
    安装 Solidity 编译器（当前使用预编译数据，跳过安装）

    说明：
    - 正常情况下需要从 solc-bin.ethereum.org 下载编译器
    - 由于网络限制，本项目使用预编译的 ABI 和 Bytecode
    - 效果完全一致，只是省去了编译步骤
    """
    print("📦 合约编译器（使用预编译数据，无需网络下载）")
    print("   ✅ 预编译数据已就绪\n")


def compile_contract():
    """
    获取合约编译产物（ABI + Bytecode）

    编译过程说明：
    1. 正常流程：读取 .sol → solc 编译 → 得到 ABI + Bytecode
    2. 当前模式：直接返回预编译好的数据（效果一致）

    ABI（Application Binary Interface）：
    - 合约的接口描述，JSON 格式
    - 告诉调用者：合约有哪些方法、参数类型、返回类型
    - 类比：就像 REST API 的 Swagger 文档

    Bytecode（字节码）：
    - Solidity 编译后的 EVM 机器码
    - 部署时发送到链上的实际数据
    - 类比：就像 Java 编译后的 .class 文件

    Returns:
        tuple: (abi, bytecode) 合约的 ABI 和字节码
    """
    abi = SIMPLE_STORAGE_ABI
    bytecode = SIMPLE_STORAGE_BYTECODE

    print("🔨 获取合约编译产物...")
    print(f"   合约名: SimpleStorage")
    print(f"   ABI 方法数: {len(abi)}")
    print(f"   字节码长度: {len(bytecode)} 字符")
    print()

    # 打印 ABI 中的方法列表
    print("   📋 合约接口（ABI）：")
    for item in abi:
        if item.get("type") == "function":
            inputs = ", ".join([f"{inp['type']} {inp['name']}" for inp in item.get("inputs", [])])
            mutability = item.get("stateMutability", "")
            print(f"      - {item['name']}({inputs}) [{mutability}]")
        elif item.get("type") == "event":
            print(f"      - 📢 事件: {item['name']}")
    print()

    return abi, bytecode


def deploy_contract(abi, bytecode, initial_value=0):
    """
    部署智能合约到区块链

    部署流程详解：
    1. 用 ABI + Bytecode 创建部署交易
    2. 签名并发送交易（to 地址为空，表示创建新合约）
    3. 等待交易确认
    4. 从回执中获取合约部署地址
    5. 通过 set() 设置初始值

    注意：部署合约本质上就是一笔特殊的交易：
    - to 地址为空（None）
    - data 字段包含合约字节码（Creation Code）
    - 矿工执行 Creation Code 后，返回的数据就是 Runtime Code（链上存储的合约代码）

    类比：就像开一家新店。你需要先选好店面（部署交易），把装修方案和菜单（Bytecode）挂上去，装修完成后就拿到了店铺地址（合约地址），然后就可以营业了！

    Args:
        abi: 合约 ABI
        bytecode: 合约字节码
        initial_value: 初始存储值（部署后通过 set 方法设置）

    Returns:
        tuple: (contract_address, contract_instance) 合约地址和实例
    """
    web3 = get_web3_instance()

    print("🚀 部署智能合约...")
    print(f"   部署者: {ACCOUNT_1_ADDRESS}")
    print(f"   初始值: {initial_value}")

    # 获取当前 nonce
    nonce = web3.eth.get_transaction_count(
        Web3.to_checksum_address(ACCOUNT_1_ADDRESS)
    )

    # 构建部署交易
    # 部署交易的特点：没有 to 地址，data 是合约字节码
    deploy_txn = {
        "from": Web3.to_checksum_address(ACCOUNT_1_ADDRESS),
        "gas": GAS_LIMIT,
        "gasPrice": GAS_PRICE,
        "nonce": nonce,
        "chainId": CHAIN_ID,
        "data": "0x" + bytecode,  # 合约字节码作为交易 data
    }

    # 签名
    signed_txn = web3.eth.account.sign_transaction(
        deploy_txn, ACCOUNT_1_PRIVATE_KEY
    )

    # 发送交易
    # 兼容不同版本 web3.py 的属性名
    raw_tx = getattr(signed_txn, 'raw_transaction', None) or signed_txn.rawTransaction
    tx_hash = web3.eth.send_raw_transaction(raw_tx)
    print(f"   交易哈希: {tx_hash.hex()}")

    # 等待确认
    print("   ⏳ 等待部署确认...")
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

    # 获取合约地址
    contract_address = receipt["contractAddress"]

    print(f"   ✅ 合约部署成功！")
    print(f"   📍 合约地址: {contract_address}")
    print(f"   ⛽ Gas 消耗: {receipt['gasUsed']}")
    print(f"   📦 所在区块: {receipt['blockNumber']}")
    print()

    # 创建合约实例（用于后续交互）
    contract_instance = web3.eth.contract(
        address=contract_address,
        abi=abi
    )

    # 如果指定了初始值，通过 set() 方法设置
    if initial_value != 0:
        print(f"   📝 设置初始值为 {initial_value}...")
        nonce = web3.eth.get_transaction_count(
            Web3.to_checksum_address(ACCOUNT_1_ADDRESS)
        )
        txn = contract_instance.functions.set(initial_value).build_transaction({
            "from": Web3.to_checksum_address(ACCOUNT_1_ADDRESS),
            "gas": GAS_LIMIT,
            "gasPrice": GAS_PRICE,
            "nonce": nonce,
            "chainId": CHAIN_ID,
        })
        signed = web3.eth.account.sign_transaction(txn, ACCOUNT_1_PRIVATE_KEY)
        raw_tx = getattr(signed, 'raw_transaction', None) or signed.rawTransaction
        tx_hash = web3.eth.send_raw_transaction(raw_tx)
        web3.eth.wait_for_transaction_receipt(tx_hash)
        print(f"   ✅ 初始值设置完成\n")

    return contract_address, contract_instance


def call_contract_read(contract_instance, method_name, *args):
    """
    调用合约的读方法（view/pure 函数）

    读方法特点：
    - 不修改区块链状态
    - 在本地节点执行（不广播到网络）
    - 完全免费（不消耗 Gas）
    - 即时返回结果

    类比：就像看餐厅菜单上的价格（只看不买）。你可以随便看，了解菜品信息，完全免费，也不需要点餐下单。只是读取数据，不会改变合约里的任何东西。

    Args:
        contract_instance: 合约实例
        method_name: 要调用的方法名
        *args: 方法参数

    Returns:
        调用结果
    """
    print(f"📖 调用读方法: {method_name}({', '.join(map(str, args))})")

    # 获取合约方法
    contract_function = contract_instance.functions[method_name]

    # call() 表示本地调用，不发交易
    result = contract_function(*args).call()

    print(f"   返回值: {result}")
    print(f"   💡 读方法免费执行，无需签名和广播")
    print()

    return result


def call_contract_write(contract_instance, method_name, *args):
    """
    调用合约的写方法（修改状态的函数）

    写方法特点：
    - 修改区块链状态
    - 需要构建交易 → 签名 → 广播 → 等待确认
    - 消耗 Gas（因为所有节点都要执行并存储结果）
    - 需要等待区块确认

    类比：就像在餐厅点菜下单（真的要吃）。你看好菜单后决定点某道菜，服务员下单（发交易），厨房开始做菜（执行合约），做好了上菜给你（返回结果）。整个过程需要花钱（Gas费），还要等待。

    Args:
        contract_instance: 合约实例
        method_name: 要调用的方法名
        *args: 方法参数

    Returns:
        dict: 交易回执
    """
    web3 = get_web3_instance()

    print(f"✏️  调用写方法: {method_name}({', '.join(map(str, args))})")

    # 获取 nonce
    nonce = web3.eth.get_transaction_count(
        Web3.to_checksum_address(ACCOUNT_1_ADDRESS)
    )

    # 获取合约方法并构建交易
    contract_function = contract_instance.functions[method_name]
    txn = contract_function(*args).build_transaction({
        "from": Web3.to_checksum_address(ACCOUNT_1_ADDRESS),
        "gas": GAS_LIMIT,
        "gasPrice": GAS_PRICE,
        "nonce": nonce,
        "chainId": CHAIN_ID,
    })

    # 签名
    signed_txn = web3.eth.account.sign_transaction(txn, ACCOUNT_1_PRIVATE_KEY)

    # 发送
    # 兼容不同版本 web3.py 的属性名
    raw_tx = getattr(signed_txn, 'raw_transaction', None) or signed_txn.rawTransaction
    tx_hash = web3.eth.send_raw_transaction(raw_tx)
    print(f"   交易哈希: {tx_hash.hex()}")

    # 等待确认
    print("   ⏳ 等待交易确认...")
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

    status = "✅ 成功" if receipt["status"] == 1 else "❌ 失败"
    print(f"   状态: {status}")
    print(f"   Gas 消耗: {receipt['gasUsed']}")
    print(f"   💡 写方法修改了链上状态，消耗了 Gas")
    print()

    return receipt


# ============================================================
# 直接运行本文件时的演示
# ============================================================
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("       📜 智能合约交互演示")
    print("=" * 60 + "\n")

    # Step 1: 安装编译器
    print("【Step 1】安装 Solidity 编译器")
    install_solidity_compiler()

    # Step 2: 编译合约
    print("【Step 2】编译合约")
    abi, bytecode = compile_contract()

    # Step 3: 部署合约
    print("【Step 3】部署合约（初始值 = 42）")
    contract_address, contract_instance = deploy_contract(abi, bytecode, initial_value=42)

    # Step 4: 读取初始值
    print("【Step 4】读取合约存储值")
    value = call_contract_read(contract_instance, "get")
    print(f"   当前值: {value}（应该是 42）\n")

    # Step 5: 修改值
    print("【Step 5】修改存储值为 100")
    call_contract_write(contract_instance, "set", 100)

    # Step 6: 再次读取，验证修改成功
    print("【Step 6】再次读取，验证修改")
    value = call_contract_read(contract_instance, "get")
    print(f"   当前值: {value}（应该是 100）\n")

    print("🎉 智能合约交互演示完成！")
