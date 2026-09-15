// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Arbitrary target/calldata forwarding.
/// Related: SEC-INPUT-001, SEC-INPUT-002, SEC-INPUT-006.
contract ArbitraryCallForwardingAttack is Test {
    function test_OpenForwardingCannotDrainApprovals() public {
        vm.skip(true);
        // supply attacker target + calldata to exec/multicall; assert no allowance drain
    }
}
