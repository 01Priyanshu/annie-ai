package com.priyanshupatra.annie

import org.junit.Assert.assertEquals
import org.junit.Test
import java.security.MessageDigest

class VaultLogicTest {
    private fun sha(s: String) = MessageDigest.getInstance("SHA-256").digest(s.toByteArray())

    @Test fun linkCodeMatchesTheLaptop() {
        // values from annie_core/vault.py link_code()
        assertEquals("314827", VaultLogic.code(sha("annie")))
        assertEquals("184374", VaultLogic.code(sha("phone-key-der")))
    }
}
