// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {TestBase, Vm} from "./TestBase.sol";
import {Vault} from "../src/Vault.sol";

/// Handler: constrains the invariant fuzzer to valid-but-adversarial sequences
/// and tracks ghost totals for the invariant to compare against.
contract VaultHandler {
    Vm internal constant vm = Vm(0x7109709ECfa91a80626fF3989D68f67F5b1DD12D);
    Vault public vault;
    uint256 public ghost_deposited;
    uint256 public ghost_withdrawn;

    constructor(Vault _vault) {
        vault = _vault;
    }

    receive() external payable {}

    function deposit(uint256 rawAmount) external {
        uint256 amount = rawAmount % 50 ether;
        vm.deal(address(this), amount);
        vault.deposit{value: amount}();
        ghost_deposited += amount;
    }

    function withdraw() external {
        uint256 recorded = vault.balances(address(this));
        if (recorded == 0) return;
        vault.withdraw();
        ghost_withdrawn += recorded;
    }
}

contract Invariants is TestBase {
    Vault internal vault;
    VaultHandler internal handler;

    function setUp() public {
        vault = new Vault();
        handler = new VaultHandler(vault);
    }

    /// Restrict the campaign to the handler (forge reads this convention).
    function targetContracts() public view returns (address[] memory targets) {
        targets = new address[](1);
        targets[0] = address(handler);
    }

    /// INV-001: the vault always holds enough ETH to cover recorded deposits.
    function invariant_solvency() public view {
        assertGe(
            address(vault).balance,
            vault.totalDeposits(),
            "vault balance must cover recorded deposits"
        );
    }

    /// INV-001 companion: internal accounting matches ghost accounting.
    function invariant_accounting_consistency() public view {
        assertEq(
            vault.totalDeposits(),
            handler.ghost_deposited() - handler.ghost_withdrawn(),
            "recorded totals match ghost accounting"
        );
    }
}
