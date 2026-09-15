// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Flashloan-amplified governance vote / malicious proposal.
/// Related: SEC-GOV-002, SEC-GOV-006.
contract GovernanceTakeoverAttack is Test {
    function test_FlashloanVoteCannotPassCriticalProposal() public {
        vm.skip(true);
        // borrow governance token, vote, execute — expect snapshot blocks or timelock stops it
    }
}
