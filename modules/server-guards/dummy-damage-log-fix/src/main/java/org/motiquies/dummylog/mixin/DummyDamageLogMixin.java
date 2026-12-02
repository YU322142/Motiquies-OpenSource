package org.motiquies.dummylog.mixin;

import com.whisent.powerful_dummy.utils.DummyEventUtils;
import java.io.PrintStream;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = DummyEventUtils.class, remap = false)
public abstract class DummyDamageLogMixin {
    @Redirect(method = "sendHurtMessage(Lnet/minecraft/server/level/ServerPlayer;)V",
            at = @At(value = "INVOKE", target = "Ljava/io/PrintStream;println(Ljava/lang/Object;)V"),
            require = 1, allow = 1, remap = false)
    private static void motiquies$suppressDamageSourcePrint(PrintStream output, Object damageSource) {
        // The following DPS packet and action bar logic remain in the original method.
    }
}
