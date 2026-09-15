// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Signature replay and permit nonce griefing.
/// Related: SEC-SIG-002, SEC-SIG-003, SEC-SIG-006.
contract SignatureReplayAttack is Test {
    function test_SignatureReplayReverts() public {
        vm.skip(true);
        // reuse signature; expect revert
    }

    function test_PermitNonceGriefHasFallback() public {
        vm.skip(true);
        // front-run permit nonce; ensure user can still approve() path
    }
}
