# Fantech MAXFIT61 Frost Wired Lighting with SignalRGB

The built-in Royuan plugin for SignalRGB controls the keys as one RGB zone. The casing underglow can be set separately to a matching **static color**. Automatic underglow updates from SignalRGB caused USB timeouts in testing, so the instructions below use the working manual method.

Tested on the **MAXFIT61 Frost Wired (MK857)** with USB ID **`3151:4003`** and internal device ID **`608`**. Other boards share this USB ID. The tool checks the internal device ID before changing the casing color.

## Match the underglow to a solid color on Windows

1. Connect the keyboard with a USB data cable. In SignalRGB, select the **Solid Color** effect, choose the color you want, and verify that the keys change. SignalRGB may list the keyboard as **Royuan device**.
2. On this GitHub page, click **Code → Download ZIP**. Extract it, then open PowerShell in the extracted folder containing `README.md` and `tools`. The tool uses Python 3 and its standard library. Run `python --version` to check that Python is available.
3. While SignalRGB is running, read the RGB value currently being sent to the keys:

   ```powershell
   python .\tools\probe-maxfit61.py --live-color
   ```

   The tool should print six hex digits, such as `FF4400`. Save that value. If you already know the exact RGB value you want, you can use it directly in step 5.

4. Quit SignalRGB completely from its system-tray menu. Closing the main window may leave it running in the tray. The tool needs the keyboard's USB control channel while it sets the underglow.
5. Apply the color to the casing. Replace `FF4400` with your six hex digits, without the leading `#`:

   ```powershell
   python .\tools\probe-maxfit61.py --match-side FF4400
   ```

   Wait for `Verified casing color #FF4400` or the equivalent message for your color. The tool reads the casing setting back to confirm the write.

6. Reopen SignalRGB. The keys follow the active effect, while the casing holds the color you set. Repeat steps 3–6 when you want to match a new solid color.

If `--live-color` produces no color or reports an unexpected frame, check the wired connection and confirm that the built-in Royuan plugin is actively controlling the keys. If setting the casing times out, confirm SignalRGB has exited before trying again. The keyboard also has **Fn + Enter** to cycle casing effects and **Fn + Shift** to cycle casing colors. [Fantech keyboard manual](https://cdn.shopify.com/s/files/1/0630/1689/4649/files/Maxfit61_F__MK857_UM_23110600.pdf?v=1699419872)

## Experimental plugin

The [experimental JavaScript plugin](experimental/Fantech_Maxfit61_Frost_Wired.js) is the version tested for automatic syncing. Keep it outside SignalRGB's `Plugins` folder while using this tutorial. The probe's `--test-side` and `--restore-side` options are retained for the original test and its test-unit settings. The procedure above uses `--live-color` and `--match-side`.

[Royuan edge-light protocol reference](https://github.com/dniminenn/sharkfin/blob/master/docs/PROTOCOL.md#edge-light)
