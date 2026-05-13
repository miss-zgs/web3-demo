"""
交易操作模块
===========

如果你只看一段话：
----------------
这就是一个「寄快递」的模拟器！区块链交易就像寄快递：先填寄件单（构建交易）→ 在单上签名（私钥签名）→ 交给快递员（广播到节点）→ 查物流确认签收（等待确认）。整个过程需要支付手续费（Gas费）。

核心概念：
---------
1. 什么是交易（Transaction）？
   - 交易是区块链上的状态变更操作
   - 任何写操作（转账、调用合约）都需要发交易
   - 读操作（查余额、读合约数据）不需要发交易，免费

2. 交易的生命周期：
   ┌────────────┐    ┌────────────┐    ┌────────────┐    ┌────────────┐    ┌────────────┐
   │  构建交易   │ →  │  私钥签名   │ →  │  广播到节点  │ →  │  矿工打包   │ →  │  写入区块   │
   └────────────┘    └────────────┘    └────────────┘    └────────────┘    └────────────┘
   
   - 构建交易：指定 from, to, value, gas, nonce 等参数
   - 私钥签名：用发送者的私钥对交易数据进行数字签名（证明身份）
   - 广播到节点：将签名后的交易发送给区块链节点
   - 矿工打包：矿工/验证者将交易收入区块
   - 写入区块：交易被永久记录在区块链上

3. 交易参数详解：
   - from: 发送者地址
   - to: 接收者地址
   - value: 转账金额（单位 Wei）
   - gas: 本次交易愿意消耗的最大 Gas 数量
   - gasPrice: 每单位 Gas 的价格
   - nonce: 发送者的交易序号（防重放）
   - chainId: 链 ID（防跨链重放）

4. Gas 费用计算：
   - 交易费 = gas_used * gas_price
   - 例如：转账用了 21000 gas，gas_price 是 20 Gwei
   - 费用 = 21000 * 20 Gwei = 420000 Gwei = 0.00042 ETH
"""

from web3 import Web3

from config import (
    get_web3_instance,
    ACCOUNT_1_ADDRESS,
    ACCOUNT_1_PRIVATE_KEY,
    ACCOUNT_2_ADDRESS,
    CHAIN_ID,
    GAS_LIMIT,
    GAS_PRICE,
)


def build_transaction(from_address, to_address, value_in_ether):
    """
    构建一笔交易（第一步：组装交易数据）

    类比：就像填写快递寄件单
    - from_address → 寄件人姓名（寄件人地址）
    - to_address → 收件人姓名（收件人地址）
    - value_in_ether → 快递里的物品价值（转账金额）
    - gas → 快递公司愿意承担的最大成本（手续费上限）
    - nonce → 寄件单的流水号（防止重复寄件）
    - gasPrice → 每单位成本的单价（手续费单价）
    - chainId → 快递公司编号（防止用A公司的单寄B公司的件）

    Args:
        from_address: 发送者地址
        to_address: 接收者地址
        value_in_ether: 转账金额（单位 ETH）

    Returns:
        dict: 构建好的交易字典
    """
    web3 = get_web3_instance()

    # 获取当前 nonce（确保交易顺序正确）
    nonce = web3.eth.get_transaction_count(Web3.to_checksum_address(from_address))

    # 将 ETH 转换为 Wei（以太坊内部统一使用 Wei）
    value_in_wei = Web3.to_wei(value_in_ether, "ether")

    # 组装交易数据
    transaction = {
        "from": Web3.to_checksum_address(from_address),
        "to": Web3.to_checksum_address(to_address),
        "value": value_in_wei,              # 转账金额（Wei）
        "gas": GAS_LIMIT,                   # Gas 上限
        "gasPrice": GAS_PRICE,              # Gas 单价
        "nonce": nonce,                     # 交易序号
        "chainId": CHAIN_ID,                # 链 ID
    }

    print(f"📝 构建交易")
    print(f"   发送方: {from_address}")
    print(f"   接收方: {to_address}")
    print(f"   金额: {value_in_ether} ETH ({value_in_wei} Wei)")
    print(f"   Nonce: {nonce}")
    print(f"   Gas Limit: {GAS_LIMIT}")
    print(f"   Gas Price: {Web3.from_wei(GAS_PRICE, 'gwei')} Gwei")
    print()

    return transaction


def sign_transaction(transaction, private_key):
    """
    用私钥签名交易（第二步：证明身份）

    原理说明：
    - 数字签名使用 ECDSA（椭圆曲线数字签名算法）
    - 签名过程：对交易数据哈希 → 用私钥加密 → 得到签名
    - 验证过程：用签名 + 交易数据 → 推导出公钥 → 验证是否匹配
    - 任何人都可以验证签名，但只有私钥持有者能生成签名

    类比：就像在寄件单上签名，快递员确认后才能寄出。你的签名证明这单是你寄件的，别人伪造不了。

    Args:
        transaction: 构建好的交易字典
        private_key: 发送者的私钥

    Returns:
        SignedTransaction: 签名后的交易对象
    """
    web3 = get_web3_instance()

    # 使用私钥对交易进行签名
    signed_txn = web3.eth.account.sign_transaction(transaction, private_key)

    print(f"✍️  交易签名完成")
    print(f"   交易哈希: {signed_txn.hash.hex()}")
    # 兼容不同版本 web3.py（v5/v6 用 rawTransaction，v7 用 raw_transaction）
    raw_tx = getattr(signed_txn, 'raw_transaction', None) or signed_txn.rawTransaction
    print(f"   签名数据长度: {len(raw_tx)} bytes")
    print()

    return signed_txn


def send_transaction(signed_transaction):
    """
    广播签名后的交易到区块链网络（第三步：发送给节点）

    流程说明：
    1. 将签名交易发送给连接的节点
    2. 节点验证签名有效性
    3. 节点将交易放入交易池（mempool）
    4. 等待矿工/验证者将其打包进区块

    类比：就像把寄件好的快递交给快递员。快递员会检查签名是否正确，然后放入运输等待区，等待转运车（矿工）来拉走。

    Args:
        signed_transaction: 签名后的交易对象

    Returns:
        str: 交易哈希（用于追踪交易状态）
    """
    web3 = get_web3_instance()

    # 发送原始交易数据到节点
    # 兼容不同版本 web3.py 的属性名
    raw_tx = getattr(signed_transaction, 'raw_transaction', None) or signed_transaction.rawTransaction
    tx_hash = web3.eth.send_raw_transaction(raw_tx)

    print(f"📡 交易已广播到网络")
    print(f"   交易哈希 (TX Hash): {tx_hash.hex()}")
    print(f"   说明：交易哈希是这笔交易的唯一标识，可用于区块浏览器中查询")
    print()

    return tx_hash


def wait_for_receipt(tx_hash, timeout=120):
    """
    等待交易被确认并获取交易回执（第四步：确认交易结果）

    什么是交易回执（Receipt）？
    - 交易被矿工打包进区块后，会生成一份"回执"
    - 回执包含：交易是否成功、实际消耗的 Gas、所在区块号、事件日志等
    - status = 1 表示成功，status = 0 表示失败（但 Gas 已消耗）

    类比：就像查看物流信息确认签收。快递员送到后会更新物流状态，告诉你快递已经签收，并显示实际花了多少运输费（Gas费）。

    Args:
        tx_hash: 交易哈希
        timeout: 最长等待时间（秒）

    Returns:
        dict: 交易回执
    """
    web3 = get_web3_instance()

    print(f"⏳ 等待交易确认中...")

    # 阻塞等待，直到交易被打包进区块
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)

    # 解析回执信息
    status = "✅ 成功" if receipt["status"] == 1 else "❌ 失败"
    gas_used = receipt["gasUsed"]
    gas_cost_wei = gas_used * GAS_PRICE
    gas_cost_ether = Web3.from_wei(gas_cost_wei, "ether")

    print(f"📋 交易回执")
    print(f"   状态: {status}")
    print(f"   区块号: {receipt['blockNumber']}")
    print(f"   实际消耗 Gas: {gas_used}")
    print(f"   交易费用: {gas_cost_ether} ETH")
    print(f"   交易哈希: {receipt['transactionHash'].hex()}")
    print()

    return receipt


def transfer_eth(from_address, to_address, amount_ether, private_key):
    """
    完整的 ETH 转账流程（封装以上四步）

    这个函数将构建 → 签名 → 广播 → 确认四个步骤串联起来，
    演示一笔交易从发起到完成的完整生命周期。

    类比：完整寄快递流程：填寄件单 → 签名 → 交给快递员 → 查物流确认签收。一条龙服务，把ETH安全送到对方账户！

    Args:
        from_address: 发送方地址
        to_address: 接收方地址
        amount_ether: 转账金额（ETH）
        private_key: 发送方私钥

    Returns:
        dict: 交易回执
    """
    print("\n" + "=" * 60)
    print(f"       💸 ETH 转账：{amount_ether} ETH")
    print(f"       {from_address[:10]}... → {to_address[:10]}...")
    print("=" * 60 + "\n")

    # Step 1: 构建交易
    print("【Step 1/4】构建交易")
    transaction = build_transaction(from_address, to_address, amount_ether)

    # Step 2: 签名交易
    print("【Step 2/4】签名交易")
    signed_txn = sign_transaction(transaction, private_key)

    # Step 3: 广播交易
    print("【Step 3/4】广播交易")
    tx_hash = send_transaction(signed_txn)

    # Step 4: 等待确认
    print("【Step 4/4】等待确认")
    receipt = wait_for_receipt(tx_hash)

    return receipt


# ============================================================
# 直接运行本文件时的演示
# ============================================================
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("       💸 ETH 转账演示")
    print("=" * 60 + "\n")

    # 从账户 1 向账户 2 转账 1 ETH
    receipt = transfer_eth(
        from_address=ACCOUNT_1_ADDRESS,
        to_address=ACCOUNT_2_ADDRESS,
        amount_ether=1.0,
        private_key=ACCOUNT_1_PRIVATE_KEY,
    )

    print("🎉 转账完成！")
    print(f"   可以在区块浏览器中通过交易哈希查看详情")
