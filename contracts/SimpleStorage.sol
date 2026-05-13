// SPDX-License-Identifier: MIT
// Solidity 版本声明：指定编译器版本范围
pragma solidity ^0.8.0;

/**
 * SimpleStorage - 最简单的智能合约示例
 * =====================================
 *
 * 这个合约演示了智能合约的核心概念：
 * 1. 状态变量（State Variable）：存储在区块链上的数据
 * 2. 写方法（Write Function）：修改状态，需要发交易，消耗 Gas
 * 3. 读方法（View Function）：只读取状态，不发交易，免费
 * 4. 事件（Event）：合约执行时发出的日志，前端可监听
 *
 * 类比理解：
 * - 合约 = 一个部署在区块链上的"程序"
 * - 状态变量 = 程序的"数据库"
 * - 写方法 = 修改数据库的 API（需要付费）
 * - 读方法 = 查询数据库的 API（免费）
 * - 事件 = 操作日志
 */
contract SimpleStorage {

    // ============================================================
    // 状态变量 - 永久存储在区块链上
    // ============================================================

    // 存储的数值（所有人都可以读取，这就是区块链的透明性）
    uint256 public storedValue;

    // 最后修改者的地址
    address public lastModifier;

    // 修改次数
    uint256 public modifyCount;

    // ============================================================
    // 事件 - 当合约状态改变时发出通知
    // ============================================================

    // 当存储值被修改时触发此事件
    // indexed 关键字允许按该字段过滤事件
    event ValueChanged(
        address indexed modifier_address,  // 谁修改的
        uint256 oldValue,                  // 旧值
        uint256 newValue,                  // 新值
        uint256 timestamp                  // 修改时间
    );

    // ============================================================
    // 构造函数 - 合约部署时执行一次
    // ============================================================

    /**
     * @dev 部署合约时设置初始值
     * @param initialValue 初始存储值
     */
    constructor(uint256 initialValue) {
        storedValue = initialValue;
        lastModifier = msg.sender;  // msg.sender = 部署合约的人的地址
        modifyCount = 0;
    }

    // ============================================================
    // 写方法 - 修改状态（需要发交易，消耗 Gas）
    // ============================================================

    /**
     * @dev 设置新的存储值
     * @param newValue 要存储的新值
     *
     * 调用此方法需要：
     * 1. 构建交易（指定调用的合约地址和方法）
     * 2. 用私钥签名
     * 3. 广播到网络
     * 4. 等待矿工打包
     *
     * 消耗 Gas 的原因：修改了区块链上的状态（所有节点都要同步更新）
     */
    function set(uint256 newValue) public {
        uint256 oldValue = storedValue;

        storedValue = newValue;
        lastModifier = msg.sender;
        modifyCount += 1;

        // 发出事件（写入交易日志，不消耗存储空间但消耗少量 Gas）
        emit ValueChanged(msg.sender, oldValue, newValue, block.timestamp);
    }

    // ============================================================
    // 读方法 - 只读取状态（免费，不发交易）
    // ============================================================

    /**
     * @dev 获取当前存储的值
     * @return 当前存储值
     *
     * view 关键字表示此函数不修改状态
     * 调用 view 函数不需要发交易，直接从本地节点读取，完全免费
     */
    function get() public view returns (uint256) {
        return storedValue;
    }

    /**
     * @dev 获取合约的完整状态信息
     * @return value 当前值
     * @return modifier_addr 最后修改者地址
     * @return count 总修改次数
     */
    function getInfo() public view returns (
        uint256 value,
        address modifier_addr,
        uint256 count
    ) {
        return (storedValue, lastModifier, modifyCount);
    }
}
