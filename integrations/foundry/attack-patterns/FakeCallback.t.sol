// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Test} from "forge-std/Test.sol";

/// @dev Fake ERC777/1155/lender callback authentication bypass.
/// Related: SEC-EXT-006, SEC-TOKEN-004/005.
contract FakeCallbackAttack is Test {
    function test_FakeCallbackCannotCredit() public {
        vm.skip(true);
        // call onToken*/callback as arbitrary contract; assert no credit/mint
    }
}
