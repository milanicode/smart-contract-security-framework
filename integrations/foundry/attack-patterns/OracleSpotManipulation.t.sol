// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Spot/slot0 price manipulation (often flashloan-amplified).
/// Related: SEC-ORACLE-002, SEC-ORACLE-006, SEC-FLASH-003.
contract OracleSpotManipulationAttack is Test {
    function test_SpotManipulationDoesNotExtractValue() public {
        vm.skip(true);
        // 1) Move pool spot violently in-tx
        // 2) Touch protocol action that reads spot
        // 3) Unwind pool; assert no net profit / protocol rejects
    }
}
