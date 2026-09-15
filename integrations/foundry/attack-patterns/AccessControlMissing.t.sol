// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Missing access control on privileged setters.
/// Related: SEC-ACCESS-003, SEC-ACCESS-009.
contract AccessControlMissingAttack is Test {
    function test_UnauthorizedSetterReverts() public {
        vm.skip(true);
        // prank non-admin; call setOracle/setFee/upgrade; expect revert
    }
}
