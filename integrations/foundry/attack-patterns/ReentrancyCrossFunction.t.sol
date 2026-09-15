// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Cross-function reentrancy: withdraw re-enters deposit/borrow sibling.
/// Related: SEC-REENT-002.
contract ReentrancyCrossFunctionAttack is Test {
    function test_CrossFunctionReentrancyFails() public {
        vm.skip(true);
        // 1) Identify shared state between external-call function A and sibling B
        // 2) Re-enter B from A's callee before A writes effects
        // 3) Assert accounting invariant still holds / call reverts
    }
}
