// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Business-logic / claim-replay / misaccounting skeleton.
/// Related: SEC-LOGIC-004, SEC-LOGIC-006.
contract BusinessLogicAttack is Test {
    function test_DoubleClaimFails() public {
        vm.skip(true);
        // claim twice; second must revert or pay zero
    }
}
