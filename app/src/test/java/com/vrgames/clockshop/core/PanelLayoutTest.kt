package com.vrgames.clockshop.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** v0.5.2 (device 2026-11-20: the note and the clock/dial panel overlapped): the frames as seen from the seat. */
class PanelLayoutTest {
    @Test
    fun theNoteStaysClearOfTheRoomAndDialPanels() {
        val hud = PanelLayout.gapDegrees(PanelLayout.NOTE, PanelLayout.HUD)
        val tool = PanelLayout.gapDegrees(PanelLayout.NOTE, PanelLayout.TOOL)
        assertTrue("note-hud $hud deg", hud >= 4.0)
        assertTrue("note-tool $tool deg", tool >= 4.0)
        // Neither panel lies wholly over the other.
        assertFalse(PanelLayout.covers(PanelLayout.TOOL, PanelLayout.NOTE.point(0.0, 0.0)))
        assertFalse(PanelLayout.covers(PanelLayout.NOTE, PanelLayout.TOOL.point(0.0, 0.0)))
    }

    @Test
    fun theOldPlacesDidTouch() {
        // 0.5.1: the note 0.50 m wide straight ahead, the dial panel at x 0.48 - the check has to catch that.
        val oldNote = PanelLayout.Placed(Vec3(0.0, 1.0, -0.66), -12.0, 0.0, 0.50, 0.13)
        val oldTool = PanelLayout.Placed(Vec3(0.48, 0.93, -0.5), -22.0, -32.0, 0.44, 0.24)
        assertTrue(PanelLayout.gapDegrees(oldNote, oldTool) < 1.0)
    }

    @Test
    fun theNoteIsAStripWithoutAFrame() {
        // v0.7.0: 0.44 x 0.10, no rim (it was 0.52 x 0.21 with its frame).
        assertEquals(0.44, PanelLayout.NOTE.frameW, 1e-9)
        assertEquals(0.10, PanelLayout.NOTE.frameH, 1e-9)
        // A pitched panel's centre stays where it was put; its top leans back (away from the seat).
        val top = PanelLayout.NOTE.point(0.0, 0.5)
        assertTrue(top.z < PanelLayout.NOTE.at.z)
        assertTrue(PanelLayout.covers(PanelLayout.NOTE, PanelLayout.NOTE.point(0.1, 0.1)))
    }

    /**
     * v0.7.0 (PICO 1130: 「游戏内 UI 会遮挡游玩画面，齿轮也会挡住面前的 UI 面板」): as seen from the seat, the things on the
     * tray (up to five, lying flat; seen 0.265 m nearer than their numbers) and the note never share a line of sight: the
     * note stands just beyond the tray, at least 2 degrees clear of every corner; and the note is low, wholly more than
     * 27 degrees under the eyes.
     */
    @Test
    fun theTrayAndTheNoteNeverCoverEachOther() {
        for (r in Shop.Room.entries) {
            val note = PanelLayout.noteFor(r)
            val noteTop = note.outline().maxOf { PanelLayout.elevation(it) }
            assertTrue("$r note top $noteTop", noteTop < -27.0)
            for (n in 1..5) {
                val dirs = note.outline().map { (it - PanelLayout.EYE).normalized() }
                for (p in PanelLayout.trayPoints(n)) {
                    assertFalse("$r tray corner $p over the note", PanelLayout.covers(note, p))
                    val d = (p - PanelLayout.EYE).normalized()
                    val gap = Math.toDegrees(kotlin.math.acos(dirs.maxOf { it.dot(d) }.coerceIn(-1.0, 1.0)))
                    assertTrue("$r, $n on the tray: corner $p is $gap degrees from the note", gap >= 2.0)
                }
            }
        }
    }

    /** v0.7.0: the tray is seen 60 degrees down (its numbers say 36): everything near comes 0.265 m nearer. */
    @Test
    fun theTrayIsSeenNearerThanItsNumbers() {
        val centre = PanelLayout.seen(Vec3(0.0, PanelLayout.TRAY_Y, PanelLayout.TRAY_Z))
        assertEquals(-60.2, PanelLayout.elevation(centre), 0.3)
        assertEquals(-36.5, PanelLayout.elevation(Vec3(0.0, PanelLayout.TRAY_Y, PanelLayout.TRAY_Z)), 0.3)
    }

    @Test
    fun theOldNoteStoodBehindTheTray() {
        // 0.6.3: written 35 degrees down, 21 cm high with its frame, and like the tray seen 0.265 m nearer; the gears
        // stood 60 degrees up, 7.5 cm above their place.
        val o = PanelLayout.facing(0.0, -35.0, 0.44, 0.13)
        val old = o.copy(at = PanelLayout.seen(o.at))
        val oldGearTop = PanelLayout.seen(Vec3(0.0, PanelLayout.TRAY_Y + 0.075, PanelLayout.TRAY_Z))
        assertTrue(PanelLayout.covers(old, oldGearTop))
    }
}
