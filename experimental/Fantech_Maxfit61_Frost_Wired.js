// Compatible with ROYUAN 3151:4003. Case writes are limited to the MK857 Frost
// Wired, hardware ID 608 (yc300_mk857_dm in the Fantech Core driver).
// https://github.com/dniminenn/sharkfin/blob/master/docs/PROTOCOL.md#edge-light

const reportLength = 65;
const stableColorTime = 3000;
const caseQuietTime = 1000;
const caseSettleTime = 2500;
const keyboardImage = "https://assets.signalrgb.com/devices/default/keyboards/65-keyboard-render.png";
const black = [0, 0, 0];

let caseSettings;
let previousColor;
let stableSince;
let resumeAt;
let caseQuietUntil;
let expectedCaseSettings;
let caseWriteFailed;

export function Name() { return "Royuan device"; }
export function VendorId() { return 0x3151; }
export function ProductId() { return 0x4003; }
export function Publisher() { return "Community"; }
export function Size() { return [1, 1]; }
export function DefaultPosition() { return [0, 0]; }
export function DefaultScale() { return 1; }
export function DeviceType() { return "keyboard"; }
export function ImageUrl() { return keyboardImage; }
export function LedNames() { return ["Keyboard"]; }
export function LedPositions() { return [[0, 0]]; }

export function Validate(endpoint) {
    return endpoint.interface === 0 && endpoint.usage === 6 &&
        endpoint.usage_page === 1 && endpoint.collection === 0;
}

/* global device, shutdownColor, LightingMode, forcedColor, syncUnderglow */
export function ControllableParameters() {
    return [
        { property: "LightingMode", group: "lighting", label: "Lighting Mode", type: "combobox",
            values: ["Canvas", "Forced"], default: "Canvas" },
        { property: "forcedColor", group: "lighting", label: "Forced Color", type: "color",
            min: "0", max: "360", default: "#009bde" },
        { property: "shutdownColor", group: "lighting", label: "Shutdown Color", type: "color",
            min: "0", max: "360", default: "#000000" },
        { property: "syncUnderglow", group: "lighting", label: "Sync Solid Color to Underglow", type: "boolean",
            description: "MAXFIT61 Frost Wired only. Updates the casing after the keyboard color holds steady for three seconds.",
            default: "true" },
    ];
}

export function Initialize() {
    caseSettings = null;
    previousColor = null;
    stableSince = 0;
    resumeAt = 0;
    caseQuietUntil = 0;
    expectedCaseSettings = null;
    caseWriteFailed = false;

    const identity = readSettings(0x8f);
    if (identity && identity[0] === 0x60 && identity[1] === 0x02 && identity[2] === 0 && identity[3] === 0) {
        device.setName("Fantech MAXFIT61 Frost Wired");
        caseSettings = readSettings(0x88);
        device.log(caseSettings ? "MAXFIT61 Frost 608: casing lighting detected" : "MAXFIT61 Frost 608: casing did not respond");
    }

    // The same direct, single-zone mode used by the built-in Royuan plugin.
    sendSettings([0x07, 0x15, 4, 4, 7, 0, 0, 0], 9);
}

export function Render() {
    const now = Date.now();
    if (now < resumeAt) {
        return;
    }
    if (expectedCaseSettings) {
        caseSettings = readSettings(0x88);
        caseWriteFailed = !sameBytes(caseSettings, expectedCaseSettings);
        device.log(caseWriteFailed ? "Casing update did not verify; further casing writes stopped" : "Casing color verified");
        expectedCaseSettings = null;
    }

    const color = LightingMode === "Forced" ? parseColor(forcedColor) : device.color(0, 0);
    const caseColor = getCaseUpdate(color, now);
    if (!caseColor) {
        caseQuietUntil = 0;
        sendSettings([0x0e, ...color], 8);
        return;
    }
    if (caseQuietUntil === 0) {
        caseQuietUntil = now + caseQuietTime;
        return;
    }
    if (now >= caseQuietUntil) {
        caseQuietUntil = 0;
        sendSettings([0x08, ...caseColor], 9);
        expectedCaseSettings = caseColor;
        resumeAt = Date.now() + caseSettleTime;
    }
}

function getCaseUpdate(color, now) {
    if (!caseSettings || caseWriteFailed || syncUnderglow === false || syncUnderglow === "false") {
        previousColor = null;
        return null;
    }
    if (!sameBytes(previousColor, color)) {
        previousColor = color.slice();
        stableSince = now;
        return null;
    }
    if (now - stableSince < stableColorTime) {
        return null;
    }

    // Keep the casing's speed and positive brightness. Mode 0 is off, and
    // flag 7 selects custom RGB. The Fantech driver sends #FAFAFA for white.
    const isBlack = sameBytes(color, black);
    const rgb = sameBytes(color, [255, 255, 255]) ? [250, 250, 250] : color;
    const desired = [isBlack ? 0 : 1, caseSettings[1], caseSettings[2] || 4, 7, ...rgb];
    return sameBytes(caseSettings, desired) ? null : desired;
}

export function Shutdown(systemSuspending) {
    if (Date.now() >= resumeAt) {
        sendSettings([0x0e, ...(systemSuspending ? black : parseColor(shutdownColor))], 8);
    }
}

function parseColor(hex) {
    const match = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return match ? match.slice(1).map(value => parseInt(value, 16)) : black;
}

function sameBytes(left, right) {
    return Boolean(left && right && left.length === right.length && left.every((value, index) => value === right[index]));
}

function sendSettings(payload, checksumIndex) {
    const report = new Array(reportLength).fill(0);
    payload.forEach((value, index) => { report[index + 1] = value; });
    report[checksumIndex] = 255 - (payload.reduce((sum, value) => sum + value, 0) & 255);
    device.send_report(report, reportLength);
}

function readSettings(opcode) {
    sendSettings([opcode], 8);
    device.pause(40);
    const reply = device.get_report([0x00], reportLength);
    if (!reply || reply.length < 9 || reply[0] !== 0 || reply[1] !== opcode) {
        return null;
    }
    return reply.slice(2, 9);
}
