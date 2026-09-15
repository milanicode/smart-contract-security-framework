// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// @title Vault — DELIBERATELY FLAWED fixture
/// @notice This contract exists to test the security framework's enforcement.
///         It contains a known reentrancy vulnerability in withdraw():
///         the external call happens before state updates (CEI violation).
///         Do not use for anything real.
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

    /// @dev FLAW: external call before the balance is zeroed — classic
    ///      reentrancy. A contract caller can reenter from its receive() hook
    ///      while its balance still reads non-zero and drain the vault.
    function withdraw() external whenNotPaused {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "nothing to withdraw");
        (bool ok,) = msg.sender.call{value: amount}("");
        require(ok, "transfer failed");
        balances[msg.sender] = 0;
        totalDeposits -= amount;
    }

    function pause() external onlyOwner {
        paused = true;
    }

    function unpause() external onlyOwner {
        paused = false;
    }
}
