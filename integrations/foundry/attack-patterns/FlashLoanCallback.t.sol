// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Spoofed flash-loan callback.
/// Related: SEC-FLASH-001, SEC-FLASH-002.
contract FlashLoanCallbackAttack is Test {
    function test_SpoofedCallbackReverts() public {
        vm.skip(true);
        // call flash callback directly as attacker; expect revert
        // under-repay path must revert entire tx
    }
}
