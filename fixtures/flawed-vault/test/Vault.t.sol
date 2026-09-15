// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {TestBase} from "./TestBase.sol";
import {Vault} from "../src/Vault.sol";

contract VaultTest is TestBase {
    Vault internal vault;
    address internal alice = address(0xA11CE);

    function setUp() public {
        vault = new Vault();
    }

    function test_deposit_and_withdraw() public {
        vm.deal(alice, 1 ether);
        vm.prank(alice);
        vault.deposit{value: 1 ether}();
        assertEq(vault.balances(alice), 1 ether, "balance recorded");
        assertEq(vault.totalDeposits(), 1 ether, "total recorded");

        vm.prank(alice);
        vault.withdraw();
        assertEq(vault.balances(alice), 0, "balance cleared");
        assertEq(alice.balance, 1 ether, "funds returned");
    }

    function test_RevertWhen_withdraw_nothing() public {
        vm.prank(alice);
        vm.expectRevert(bytes("nothing to withdraw"));
        vault.withdraw();
    }

    function test_RevertWhen_pause_unauthorized_access() public {
        vm.prank(alice);
        vm.expectRevert(bytes("not owner"));
        vault.pause();
    }

    function test_RevertWhen_unpause_unauthorized_access() public {
        vm.prank(alice);
        vm.expectRevert(bytes("not owner"));
        vault.unpause();
    }

    /// Round-trip property: depositing then withdrawing the same amount never
    /// profits the caller and never loses their funds (evidence for SEC-MATH-001).
    function testFuzz_roundTrip_no_profit(uint96 rawAmount) public {
        uint256 amount = bound(uint256(rawAmount), 1, 100 ether);
        vm.deal(alice, amount);
        vm.prank(alice);
        vault.deposit{value: amount}();
        vm.prank(alice);
        vault.withdraw();
        assertEq(alice.balance, amount, "round trip preserves caller funds");
        assertEq(vault.balances(alice), 0, "no residual balance");
    }
}
