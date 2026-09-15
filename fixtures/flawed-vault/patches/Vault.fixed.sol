// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// @title Vault — FIXED variant of the fixture
/// @notice Same contract with the reentrancy fixed (checks-effects-interactions).
///         Enforcement tests copy this over src/Vault.sol to build the
///         "clean path" scenario.
contract Vault {
    address public owner;
    bool public paused;
    mapping(address => uint256) public balances;
    uint256 public totalDeposits;

    constructor() {
        owner = msg.sender;
    }

    modifier onlyOwner() {
        require(msg.sender == owner, "not owner");
        _;
    }

    modifier whenNotPaused() {
        require(!paused, "paused");
        _;
    }

    function deposit() external payable whenNotPaused {
        balances[msg.sender] += msg.value;
        totalDeposits += msg.value;
    }

    /// @dev FIXED: balance is zeroed BEFORE the external call
    ///      (checks-effects-interactions), so a reentrant call sees a zero
    ///      balance and reverts.
    function withdraw() external whenNotPaused {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "nothing to withdraw");
        balances[msg.sender] = 0;
        totalDeposits -= amount;
        (bool ok,) = msg.sender.call{value: amount}("");
        require(ok, "transfer failed");
    }

    function pause() external onlyOwner {
        paused = true;
    }

    function unpause() external onlyOwner {
        paused = false;
    }
}
