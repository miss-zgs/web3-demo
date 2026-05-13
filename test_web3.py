"""
Web3.0 自动化测试脚本
====================

测试流程说明：
- 本测试使用 pytest 框架
- 连接 Ganache 本地测试链
- 每个测试用例验证一个核心功能

测试策略：
- 测试连接 → 测试账户 → 测试转账 → 测试合约
- 每个测试独立验证，确保区块链操作的正确性
- 通过断言验证链上状态变化

运行方式：
    pytest test_web3.py -v        # 运行所有测试（详细模式）
    pytest test_web3.py -v -s     # 运行并显示 print 输出
    pytest test_web3.py::TestConnection -v  # 只运行连接测试

测试核心思想：
- 区块链的操作结果是确定性的（同样的输入 → 同样的输出）
- 所有状态变化都可以通过链上查询验证
- 测试就是："执行操作 → 查询链上结果 → 断言是否符合预期"
"""

import pytest
from web3 import Web3

from config import (
    get_web3_instance,
    ACCOUNT_1_ADDRESS,
    ACCOUNT_1_PRIVATE_KEY,
    ACCOUNT_2_ADDRESS,
    GANACHE_URL,
)
from account import get_balance, get_nonce, create_new_account
from transaction import build_transaction, sign_transaction, send_transaction, wait_for_receipt
from contract import install_solidity_compiler, compile_contract, deploy_contract, call_contract_read, call_contract_write


# ============================================================
# Pytest Fixtures（测试前置准备）
# ============================================================

@pytest.fixture(scope="session")
def web3():
    """
    创建 Web3 连接实例（整个测试会话共用一个）

    fixture 说明：
    - scope="session" 表示整个测试过程只创建一次
    - 所有测试用例共享这个连接
    """
    web3_instance = get_web3_instance()
    assert web3_instance.is_connected(), "无法连接到 Ganache，请确保已启动！"
    return web3_instance


@pytest.fixture(scope="session")
def compiled_contract():
    """
    编译合约（整个测试会话只编译一次）

    说明：编译是耗时操作，使用 session scope 避免重复编译
    """
    install_solidity_compiler()
    abi, bytecode = compile_contract()
    return abi, bytecode


@pytest.fixture
def deployed_contract(compiled_contract):
    """
    部署一个新合约实例（每个需要合约的测试用例都部署一个新的）

    说明：每个测试独立部署，确保测试之间不互相影响
    """
    abi, bytecode = compiled_contract
    contract_address, contract_instance = deploy_contract(abi, bytecode, initial_value=42)
    return contract_address, contract_instance


# ============================================================
# 测试类 1：网络连接测试
# ============================================================

class TestConnection:
    """
    测试区块链网络连接

    验证目标：
    - 能否成功连接到 Ganache 节点
    - 能否获取网络基本信息（链 ID、区块号）
    """

    def test_is_connected(self, web3):
        """测试：能否连接到区块链节点"""
        # 断言：连接状态为 True
        assert web3.is_connected() is True
        print(f"✅ 连接成功，节点地址: {GANACHE_URL}")

    def test_chain_id(self, web3):
        """测试：获取链 ID（Ganache 默认为 1337）"""
        chain_id = web3.eth.chain_id
        # Ganache 的 chain_id 通常是 1337
        assert chain_id > 0
        print(f"✅ Chain ID: {chain_id}")

    def test_block_number(self, web3):
        """测试：能否获取当前区块高度"""
        block_number = web3.eth.block_number
        # 区块高度应该 >= 0
        assert block_number >= 0
        print(f"✅ 当前区块高度: {block_number}")

    def test_gas_price(self, web3):
        """测试：能否获取当前 Gas 价格"""
        gas_price = web3.eth.gas_price
        assert gas_price > 0
        print(f"✅ Gas Price: {Web3.from_wei(gas_price, 'gwei')} Gwei")


# ============================================================
# 测试类 2：账户管理测试
# ============================================================

class TestAccount:
    """
    测试账户相关功能

    验证目标：
    - 创建新账户的正确性
    - 余额查询的正确性
    - Nonce 查询的正确性
    """

    def test_create_account(self):
        """
        测试：创建新账户

        验证点：
        1. 返回的地址格式正确（0x 开头，42 个字符）
        2. 返回的私钥格式正确（0x 开头，66 个字符）
        3. 地址是合法的以太坊地址
        """
        account_info = create_new_account()

        # 地址格式验证
        assert account_info["address"].startswith("0x")
        assert len(account_info["address"]) == 42

        # 私钥格式验证
        assert account_info["private_key"].startswith("0x")
        assert len(account_info["private_key"]) == 66

        # 地址有效性验证
        assert Web3.is_address(account_info["address"])

        print(f"✅ 新账户地址: {account_info['address']}")

    def test_get_balance(self, web3):
        """
        测试：查询 Ganache 预设账户余额

        验证点：
        - Ganache 默认每个账户有 100 ETH（可能因之前操作减少）
        - 余额应大于 0
        """
        balance = get_balance(ACCOUNT_1_ADDRESS)

        # 余额应大于 0（Ganache 预设 100 ETH）
        assert balance["ether"] > 0
        assert balance["wei"] > 0

        print(f"✅ 账户余额: {balance['ether']} ETH")

    def test_get_nonce(self, web3):
        """
        测试：查询账户 Nonce

        验证点：
        - Nonce 应为非负整数
        - 新账户 Nonce 为 0，发过交易后递增
        """
        nonce = get_nonce(ACCOUNT_1_ADDRESS)

        # Nonce 应为非负整数
        assert isinstance(nonce, int)
        assert nonce >= 0

        print(f"✅ 当前 Nonce: {nonce}")


# ============================================================
# 测试类 3：交易测试
# ============================================================

class TestTransaction:
    """
    测试 ETH 转账功能

    验证目标：
    - 交易构建的正确性
    - 签名的有效性
    - 转账后余额变化的正确性
    - 交易回执的完整性
    """

    def test_build_transaction(self):
        """
        测试：构建交易数据

        验证点：
        - 交易包含所有必要字段
        - 金额转换正确
        """
        txn = build_transaction(ACCOUNT_1_ADDRESS, ACCOUNT_2_ADDRESS, 1.0)

        # 验证交易字段完整
        assert "from" in txn
        assert "to" in txn
        assert "value" in txn
        assert "gas" in txn
        assert "gasPrice" in txn
        assert "nonce" in txn
        assert "chainId" in txn

        # 验证金额转换正确（1 ETH = 10^18 Wei）
        assert txn["value"] == Web3.to_wei(1.0, "ether")

        print(f"✅ 交易构建成功，nonce={txn['nonce']}")

    def test_sign_transaction(self):
        """
        测试：交易签名

        验证点：
        - 签名后返回签名交易对象
        - 包含原始交易数据（raw_transaction）
        - 包含交易哈希
        """
        txn = build_transaction(ACCOUNT_1_ADDRESS, ACCOUNT_2_ADDRESS, 0.5)
        signed = sign_transaction(txn, ACCOUNT_1_PRIVATE_KEY)

        # 验证签名结果
        raw_tx = getattr(signed, 'raw_transaction', None) or signed.rawTransaction
        assert raw_tx is not None
        assert len(raw_tx) > 0
        assert signed.hash is not None

        print(f"✅ 签名成功，hash={signed.hash.hex()[:20]}...")

    def test_transfer_eth(self, web3):
        """
        测试：完整的 ETH 转账流程

        这是最重要的集成测试！验证点：
        1. 转账前记录双方余额
        2. 执行转账
        3. 转账后验证：
           - 发送方余额减少（转账金额 + Gas 费）
           - 接收方余额增加（恰好等于转账金额）
           - 交易回执状态为成功
        """
        transfer_amount = 0.5  # 转账 0.5 ETH

        # 记录转账前余额
        balance_1_before = web3.eth.get_balance(
            Web3.to_checksum_address(ACCOUNT_1_ADDRESS)
        )
        balance_2_before = web3.eth.get_balance(
            Web3.to_checksum_address(ACCOUNT_2_ADDRESS)
        )

        # 执行转账：构建 → 签名 → 广播 → 等待
        txn = build_transaction(ACCOUNT_1_ADDRESS, ACCOUNT_2_ADDRESS, transfer_amount)
        signed = sign_transaction(txn, ACCOUNT_1_PRIVATE_KEY)
        tx_hash = send_transaction(signed)
        receipt = wait_for_receipt(tx_hash)

        # 验证交易成功
        assert receipt["status"] == 1, "交易失败！"

        # 验证余额变化
        balance_1_after = web3.eth.get_balance(
            Web3.to_checksum_address(ACCOUNT_1_ADDRESS)
        )
        balance_2_after = web3.eth.get_balance(
            Web3.to_checksum_address(ACCOUNT_2_ADDRESS)
        )

        transfer_amount_wei = Web3.to_wei(transfer_amount, "ether")

        # 接收方余额应恰好增加转账金额
        assert balance_2_after - balance_2_before == transfer_amount_wei

        # 发送方余额应减少（转账金额 + Gas 费用）
        assert balance_1_before - balance_1_after > transfer_amount_wei  # 大于因为有 Gas

        print(f"✅ 转账 {transfer_amount} ETH 成功！")
        print(f"   接收方余额增加: {Web3.from_wei(balance_2_after - balance_2_before, 'ether')} ETH")
        print(f"   发送方余额减少: {Web3.from_wei(balance_1_before - balance_1_after, 'ether')} ETH（含 Gas）")


# ============================================================
# 测试类 4：智能合约测试
# ============================================================

class TestContract:
    """
    测试智能合约的完整生命周期

    验证目标：
    - 合约编译正确
    - 合约部署成功
    - 读方法返回正确值
    - 写方法成功修改状态
    - 状态变更可验证
    """

    def test_compile_contract(self, compiled_contract):
        """
        测试：合约编译

        验证点：
        - ABI 非空且包含方法定义
        - Bytecode 非空
        """
        abi, bytecode = compiled_contract

        # ABI 应为非空列表
        assert isinstance(abi, list)
        assert len(abi) > 0

        # 字节码应为非空字符串
        assert isinstance(bytecode, str)
        assert len(bytecode) > 0

        # ABI 中应包含我们定义的方法
        method_names = [item["name"] for item in abi if item.get("type") == "function"]
        assert "set" in method_names
        assert "get" in method_names
        assert "getInfo" in method_names

        print(f"✅ 合约编译成功，包含方法: {method_names}")

    def test_deploy_contract(self, deployed_contract):
        """
        测试：合约部署

        验证点：
        - 返回有效的合约地址
        - 地址格式正确
        """
        contract_address, contract_instance = deployed_contract

        # 合约地址应为有效地址
        assert Web3.is_address(contract_address)
        assert contract_address.startswith("0x")
        assert len(contract_address) == 42

        print(f"✅ 合约部署成功: {contract_address}")

    def test_read_initial_value(self, deployed_contract):
        """
        测试：读取合约初始值

        验证点：
        - 部署时设置 initialValue=42
        - 调用 get() 应返回 42
        """
        _, contract_instance = deployed_contract

        # 读取初始值
        value = call_contract_read(contract_instance, "get")

        # 部署时设置为 42
        assert value == 42

        print(f"✅ 初始值正确: {value}")

    def test_write_and_read(self, deployed_contract):
        """
        测试：写入数据后读取验证

        这是合约最核心的测试！验证点：
        1. 调用 set(100) 修改状态
        2. 调用 get() 验证返回 100
        3. 再次 set(999)
        4. 再次 get() 验证返回 999

        这验证了：
        - 写方法确实修改了链上状态
        - 读方法能正确反映最新状态
        - 多次修改都被正确记录
        """
        _, contract_instance = deployed_contract

        # 第一次修改：设置为 100
        receipt = call_contract_write(contract_instance, "set", 100)
        assert receipt["status"] == 1, "写入交易失败！"

        # 验证
        value = call_contract_read(contract_instance, "get")
        assert value == 100, f"期望 100，实际 {value}"

        # 第二次修改：设置为 999
        receipt = call_contract_write(contract_instance, "set", 999)
        assert receipt["status"] == 1, "写入交易失败！"

        # 验证
        value = call_contract_read(contract_instance, "get")
        assert value == 999, f"期望 999，实际 {value}"

        print(f"✅ 合约读写验证通过: 42 → 100 → 999")

    def test_get_info(self, deployed_contract):
        """
        测试：获取合约完整状态信息

        验证点：
        - getInfo() 返回三个值：value, lastModifier, modifyCount
        - 数据类型和内容正确
        """
        _, contract_instance = deployed_contract

        # 先写入一个值确保有修改记录
        call_contract_write(contract_instance, "set", 777)

        # 获取完整信息
        info = call_contract_read(contract_instance, "getInfo")

        # info 应为元组：(value, lastModifier, modifyCount)
        assert len(info) == 3
        assert info[0] == 777  # 最新值
        assert Web3.is_address(info[1])  # 最后修改者是有效地址
        assert info[2] >= 1  # 至少修改过 1 次

        print(f"✅ 合约状态: 值={info[0]}, 修改者={info[1][:10]}..., 次数={info[2]}")


# ============================================================
# 运行入口
# ============================================================
if __name__ == "__main__":
    # 使用 pytest 运行，-v 详细模式，-s 显示 print 输出
    pytest.main([__file__, "-v", "-s"])
