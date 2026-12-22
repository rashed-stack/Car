"""Round 6 (G1): the spoken confirmation question, short and in the person's language (English or Arabic).

Spec leaf brain.policy_defaults.confirmation_prompt: "Says, in one or two sentences, what will happen and through
which account, to whom (the first recipient and how many more), the first words or the item, what it costs when it
costs anything (the deep model: its cost class), and whether it can be undone; then how to answer ... The paired
phone shows the same question with the full text".

Pure text: no model call, no network, no file write. The way to answer does not change here: a crown hold or the
paired phone; a spoken yes only for a forget (policy.SPOKEN_YES_ANSWERS, decided by the policy, never by the
language). Design: design/rev-c/round6/DESIGN-MIND.md section 2, with the plan check's changes P02 to P11
(design/rev-c/round6/CHECK-PLAN.md); the Arabic is worded as the plan check reworded it (P05, P07, P08) and still
needs a native Gulf speaker's review.

Every string the question is built from lives in TEXT below, the English and the Arabic side by side;
tests/test_round6_question.py checks that every entry has both and that they carry the same placeholders. Names,
addresses, device words and the person's own text are data, never translated.
"""
from __future__ import annotations

import bisect
import re
import unicodedata
from functools import lru_cache

from .. import house_reach, house_rule

# key: (English, Arabic). The Arabic speaks to the person in the generic masculine imperative and speaks of the robot
# in the masculine first person (spec expression_rules[6]).
TEXT: dict[str, tuple[str, str]] = {
    # how to answer: the last sentence of every question (unchanged in English: session.HOW_TO_ANSWER)
    "answer_crown_or_phone": ("Hold my crown to allow it, or say no.", "اضغط على تاجي مطوّلًا للسماح، أو قل «لا»."),
    "answer_phone": ("Allow it on your phone, or say no.", "اسمح بذلك من هاتفك، أو قل «لا»."),
    "answer_voice_ok": ("Say yes or no.", "قل نعم أو لا."),
    # fix round (M09): it is also said for a lock or a camera, which send nothing
    # fix round 2 (Y05): worded as the second review asked
    "spoken_yes_reminder": ("A spoken yes doesn't allow it.", "كلمة «نعم» وحدها لا تسمح بشيء."),
    # the deep model (P05: with its undo clause)
    "deep": ("That needs my bigger model, which costs more, and it can't be undone.",
             "هذا يحتاج إلى نموذجي الأكبر، وتكلفته أعلى، ولا يمكن التراجع عن ذلك."),
    # sentence 1: what will happen, to whom, through which account, the first words or the item; whether it can be undone
    "frame": ("{action}{who}{via}{item}; {undo}.", "{action}{who}{via}{item}، {undo}."),
    # round 7, fix round 2 (N14): a house question that can say neither truthfully says nothing about undoing
    "frame_no_undo": ("{action}{who}{via}{item}.", "{action}{who}{via}{item}."),
    # what will happen
    "act_send": ("I'll send this", "سأرسل هذا"),
    "act_send_bare": ("I'll send a message", "سأرسل رسالة"),
    "act_share": ("I'll share this", "سأشارك هذا"),
    "act_share_bare": ("I'll share it", "سأشاركه"),
    "act_delete": ("I'll delete this", "سأحذف هذا"),
    "act_delete_bare": ("I'll delete it", "سأحذفه"),
    "act_cart": ("I'll add to the cart", "سأضيف هذا إلى السلة"),
    "act_event": ("I'll create an event", "سأنشئ موعدًا"),
    "act_skill": ("I'll install the skill", "سأثبّت المهارة"),
    "act_forget": ("I'll forget the note", "سأنسى الملاحظة"),
    "act_lock": ("I'll lock {device}", "سأقفل {device}"),
    "act_unlock": ("I'll unlock {device}", "سأفتح قفل {device}"),
    "act_open": ("I'll open {device}", "سأفتح {device}"),
    "act_close": ("I'll close {device}", "سأغلق {device}"),
    "act_camera": ("I'll show {device}", "سأعرض الكاميرا {device}"),
    # fix round 6 (U04): the camera's snapshot service saves a picture to a file on the house computer; it shows nothing
    "act_camera_save": ("I'll save a picture from {device}", "سأحفظ صورة من الكاميرا {device}"),
    "act_camera_save_place": ("I'll save a picture from {device}", "سأحفظ صورة من كاميرا {device}"),
    "act_turn_on": ("I'll turn on {device}", "سأشغّل {device}"),
    "act_turn_off": ("I'll turn off {device}", "سأطفئ {device}"),
    "act_arm": ("I'll arm {device}", "سأشغّل الإنذار {device}"),         # fix round (M09): the alarm is named
    "act_disarm": ("I'll disarm {device}", "سأوقف الإنذار {device}"),
    # fix round (M02, M06): the action is taken from the device's domain and the service, never only the tool's name
    "act_camera_on": ("I'll turn on {device}", "سأشغّل الكاميرا {device}"),
    "act_camera_off": ("I'll turn off {device}", "سأطفئ الكاميرا {device}"),
    "act_toggle": ("I'll toggle {device}", "سأبدّل حالة {device}"),    # round 7: "toggle" (was "switch ... to its other state")
    "act_toggle_lock": ("I'll lock or unlock {device}", "سأقفل {device} أو أفتح قفله"),
    # round 7, fix round 1 (M7-108): with two devices the Arabic pronoun is the dual, with more the plural
    "act_toggle_lock_two": ("I'll lock or unlock {device}", "سأقفل {device} أو أفتح قفليهما"),
    "act_toggle_lock_many": ("I'll lock or unlock {device}", "سأقفل {device} أو أفتح أقفالها"),
    "act_script": ("I'll run the {device} script", "سأشغّل البرنامج {device}"),
    "act_scene": ("I'll set the {device} scene", "سأفعّل المشهد {device}"),
    "act_automation": ("I'll run the {device} automation", "سأشغّل الأتمتة {device}"),
    "act_read_state": ("I'll read the state of {device}", "سأقرأ حالة {device}"),
    "act_list_devices": ("I'll read the list of house devices", "سأقرأ قائمة أجهزة المنزل"),
    # fix round 3 (W04): a read that names no device reads every device's state; a read or list of the cameras
    "act_read_all": ("I'll read the state of every house device", "سأقرأ حالة كل أجهزة المنزل"),
    "act_read_cameras": ("I'll read the state of the house cameras", "سأقرأ حالة كاميرات المنزل"),
    "act_list_cameras": ("I'll read the list of house cameras", "سأقرأ قائمة كاميرات المنزل"),
    # fix round 5 (V13): the house system's own date and time read reaches no device
    "act_read_clock": ("I'll read the date and time", "سأقرأ التاريخ والوقت"),
    # fix round 4 (V04): a camera's picture played on a media player
    "act_camera_media": ("I'll show a camera on {device}", "سأعرض كاميرا على {device}"),
    # fix round 4 (V05): the Arabic verbs that carry a noun ("الإنذار", "الكاميرا") before "every device ..." take the
    # noun in construct ("سأوقف إنذار كل جهاز في ..."); the English is the plain form
    "act_arm_place": ("I'll arm {device}", "سأشغّل إنذار {device}"),
    "act_disarm_place": ("I'll disarm {device}", "سأوقف إنذار {device}"),
    "act_toggle_alarm_place": ("I'll arm or disarm {device}", "سأشغّل إنذار {device} أو أوقفه"),
    "act_camera_place": ("I'll show {device}", "سأعرض كاميرا {device}"),
    "act_camera_on_place": ("I'll turn on {device}", "سأشغّل كاميرا {device}"),
    "act_camera_off_place": ("I'll turn off {device}", "سأطفئ كاميرا {device}"),
    "on_device": (" on {device}", " على {device}"),                 # a house tool with no entry that names a device
    # fix round 2 (house commands, H3): a position call, a toggle of a cover or an alarm, several devices, and a call
    # on a lock, alarm panel, camera or door that the brain cannot name
    "act_move": ("I'll move {device} to {n}%", "سأحرّك {device} إلى {n}٪"),
    "act_toggle_cover": ("I'll open or close {device}", "سأفتح {device} أو أغلقه"),
    "act_toggle_alarm": ("I'll arm or disarm {device}", "سأشغّل الإنذار {device} أو أوقفه"),
    "act_toggle_cover_two": ("I'll open or close {device}", "سأفتح {device} أو أغلقهما"),       # M7-108, as above
    "act_toggle_cover_many": ("I'll open or close {device}", "سأفتح {device} أو أغلقها"),
    "act_toggle_alarm_two": ("I'll arm or disarm {device}", "سأشغّل الإنذار {device} أو أوقفهما"),
    "act_toggle_alarm_many": ("I'll arm or disarm {device}", "سأشغّل الإنذار {device} أو أوقفها"),
    "dev_1": (" and 1 more", " وجهازًا آخر"),
    # fix round 4 (V05): after a preposition ("على «porch» وجهازٍ آخر") the Arabic takes the genitive
    "dev_1_gen": (" and 1 more", " وجهازٍ آخر"),
    # fix round 4 (H5): a call that also selects devices by area id, floor, label or device id
    # round 7 (wording pass): "and other devices" replaces the count as well ("and 1 more and other devices it
    # reaches" was 9 words); the phone lists every argument
    "dev_unseen": (" and other devices", " وأجهزة أخرى"),
    "dev_2": (" and 2 more", " وجهازين آخرين"),
    "dev_few": (" and {n} more", " و{n} أجهزة أخرى"),
    "dev_many": (" and {n} more", " و{n} جهازًا آخر"),
    # round 7 (wording pass): 9 words in English (from 13) and 11 in Arabic (from 15), the same three verbs
    "undo_may_open": ("this may unlock, disarm or open, and can't be undone",
                      "وقد يفتح ذلك قفلًا أو بابًا أو يوقف إنذارًا بلا رجعة"),
    # round 7, the house step, fix round 3 (HOUSE-R201): for a call that reaches many devices, what it does to the locks,
    # doors, alarms and cameras among them, in the place of the general warning above (the Arabic is new: native review)
    "undo_strict": ("this {what}, and can't be undone", "وهذا {what} بلا رجعة"),
    "strict_and": (", ", " و"),
    "strict_and_last": (" and ", " و"),
    "strict_and_more": ("{what} and more", "{what} وغير ذلك"),
    "strict_unlock": ("unlocks {what}", "يفتح {what}"),
    "strict_may_unlock": ("may unlock {what}", "قد يفتح {what}"),
    "strict_disarm": ("disarms {what}", "يوقف {what}"),
    "strict_may_disarm": ("may disarm {what}", "قد يوقف {what}"),
    "strict_open": ("opens {what}", "يفتح {what}"),
    "strict_may_open": ("may open {what}", "قد يفتح {what}"),
    "strict_show": ("shows {what}", "يعرض {what}"),
    "strict_may_show": ("may show {what}", "قد يعرض {what}"),
    "strict_save": ("saves a picture from {what}", "يحفظ صورة من {what}"),
    "strict_may_save": ("may save a picture from {what}", "قد يحفظ صورة من {what}"),
    "strict_may_camera": ("may show or turn off {what}", "قد يعرض أو يطفئ {what}"),
    "strict_off": ("turns off {what}", "يطفئ {what}"),
    "strict_may_off": ("may turn off {what}", "قد يطفئ {what}"),
    "strict_on": ("turns on {what}", "يشغّل {what}"),
    "strict_may_on": ("may turn on {what}", "قد يشغّل {what}"),
    "strict_may_change": ("may change {what}", "قد يغيّر {what}"),
    "strict_read": ("reads the state of {what}", "يقرأ حالة {what}"),
    "strict_may_read": ("may read the state of {what}", "قد يقرأ حالة {what}"),
    "strict_reach": ("reaches {what}", "يصل إلى {what}"),
    # one device by its name: the Arabic says its kind first, where the verb alone does not
    "strict_dev_lock": ("{device}", "قفل {device}"),
    "strict_dev_alarm": ("{device}", "الإنذار {device}"),
    "strict_dev_camera": ("{device}", "الكاميرا {device}"),
    # how many of a kind (Arabic: one, two, 3 to 10, 11 on)
    "n_lock_1": ("1 lock", "قفلًا واحدًا"), "n_lock_2": ("2 locks", "قفلين"),
    "n_lock_few": ("{n} locks", "{n} أقفال"), "n_lock_many": ("{n} locks", "{n} قفلًا"),
    "n_door_1": ("1 door", "بابًا واحدًا"), "n_door_2": ("2 doors", "بابين"),
    "n_door_few": ("{n} doors", "{n} أبواب"), "n_door_many": ("{n} doors", "{n} بابًا"),
    "n_alarm_1": ("1 alarm", "إنذارًا واحدًا"), "n_alarm_2": ("2 alarms", "إنذارين"),
    "n_alarm_few": ("{n} alarms", "{n} إنذارات"), "n_alarm_many": ("{n} alarms", "{n} إنذارًا"),
    "n_valve_1": ("1 valve", "صمامًا واحدًا"), "n_valve_2": ("2 valves", "صمامين"),
    "n_valve_few": ("{n} valves", "{n} صمامات"), "n_valve_many": ("{n} valves", "{n} صمامًا"),
    "n_blind_1": ("1 blind", "ستارة واحدة"), "n_blind_2": ("2 blinds", "ستارتين"),
    "n_blind_few": ("{n} blinds", "{n} ستائر"), "n_blind_many": ("{n} blinds", "{n} ستارة"),
    "n_camera_1": ("1 camera", "كاميرا واحدة"), "n_camera_2": ("2 cameras", "كاميرتين"),
    "n_camera_few": ("{n} cameras", "{n} كاميرات"), "n_camera_many": ("{n} cameras", "{n} كاميرا"),
    "n_device_1": ("1 security device", "جهازًا أمنيًا واحدًا"), "n_device_2": ("2 security devices", "جهازين أمنيين"),
    "n_device_few": ("{n} security devices", "{n} أجهزة أمنية"),
    "n_device_many": ("{n} security devices", "{n} جهازًا أمنيًا"),
    "n_reach_1": ("1 security device", "جهاز أمني واحد"),              # (after a preposition)
    "n_other_1": ("1 more security device", "جهاز أمني آخر"),
    "n_other_2": ("2 more security devices", "جهازين أمنيين آخرين"),
    "n_other_few": ("{n} more security devices", "{n} أجهزة أمنية أخرى"),
    "n_other_many": ("{n} more security devices", "{n} جهازًا أمنيًا آخر"),
    # on the phone: a line for each of them, then how many more there are, by their kinds
    "phone_strict": ("This {what} ({id})", "هذا {what} ({id})"),
    "phone_strict_more": ("And {n} more {kinds}, not named here", "وأخرى لم تُذكر هنا بأسمائها ({kinds}): {n}"),
    "kinds_or": (", ", "، "),
    "kinds_or_last": (" or ", " أو "),
    "kind_lock": ("locks", "أقفال"), "kind_door": ("doors", "أبواب"), "kind_alarm": ("alarms", "إنذارات"),
    "kind_valve": ("valves", "صمامات"), "kind_blind": ("blinds", "ستائر"), "kind_camera": ("cameras", "كاميرات"),
    "kind_device": ("security devices", "أجهزة أمنية"),
    # a tool with no entry: no verb is guessed. English adds the tool's own words (data); Arabic says a tool will run
    # and that its name is on the phone (the via_unknown entries)
    "act_unknown": ("I'll", "سأنفّذ أداة"),
    # round 7 (U3-02): a house call the brain cannot name is spoken "I'll operate <device>", a verb that promises no
    # effect (the tool's own words read oddly, "I'll light turn on with on the Lamp"); the phone shows the tool and
    # every argument
    "act_house_command": ("I'll operate {device}", "سأتحكّم في {device}"),
    # round 7 (U3-22): the house system's generic switch-on of a lock is spoken with the call's own words, not "lock"
    "act_lock_on": ("I'll turn on {device}", "سأشغّل {device}"),
    # the device of a house call: the owner's name for the row, else the entity's words (P07)
    "device": ("the {name}", "«{name}»"),
    "device_arabic_name": ("the {name}", "{name}"),
    # fix round 3 (W03, W08): a call that names no device, or names "all", reaches every device it can; an area
    # call reaches every device there (the Arabic is the same form after a verb, a noun or a preposition)
    "device_unnamed": ("every house device it reaches", "كل جهاز في المنزل يصل إليه الأمر"),
    "device_area": ("every device in {name}", "كل جهاز في {name}"),
    # round 7, fix rounds 1 and 2 (N8, N15): a device whose whole name is also another row's is told apart by its room,
    # and by its entity id when the room does not do it
    "device_in_room": ("{device} in {area}", "{device} في {area}"),
    "device_told_apart": ("{device} (id {id})", "{device} (معرّفه {id})"),
    # to whom (P02: today's recipient fields plus cc, bcc, attendees, invitees, participants)
    "to": (" to {first}{more}", " إلى {first}{more}"),
    "to_share": (" with {first}{more}", " مع {first}{more}"),        # fix round (M09): one shares with someone
    "to_unknown": (" to {first}{more}", " لـ {first}{more}"),         # fix round (M09): after the account in Arabic
    "invite": (" for {first}{more}", " وأدعو إليه {first}{more}"),
    "more_1": (" and 1 more", " ومستلم آخر"),
    "more_2": (" and 2 more", " ومستلمَين آخرَين"),
    "more_few": (" and {n} more", " و{n} مستلمين آخرين"),         # 3 to 10: the number as a word in Arabic (P08)
    "more_many": (" and {n} more", " و{n} مستلمًا آخر"),          # 11 on
    "inv_1": (" and 1 more", " وشخصًا آخر"),
    "inv_2": (" and 2 more", " وشخصين آخرين"),
    "inv_few": (" and {n} more", " و{n} أشخاص آخرين"),
    "inv_many": (" and {n} more", " و{n} شخصًا آخر"),
    # through which account
    "via": (" through {account}", " عبر {account}"),
    "via_cart": (" through {account}", " في {account}"),
    "via_unknown": (" through {account}", " من {account}"),
    "unknown_tail": ("", "، اسمها على الهاتف"),
    # the first words or the item
    "item": (': "{words}"', ": «{words}»"),
    # whether it can be undone
    "undo_cannot": ("it can't be undone", "ولا يمكن التراجع عن ذلك"),
    "undo_can": ("it can be undone", "ويمكن التراجع عن ذلك"),
    "undo_none": ("it changes nothing", "ولن يتغيّر شيء"),             # fix round (M02): a read changes nothing
    "undo_remove_later": ("you can remove it later", "ويمكن حذفها لاحقًا"),
    "undo_days": ("you can undo it for {days}", "ويمكنك استرجاعها خلال {days}"),
    "days_1": ("1 day", "يوم واحد"),
    "days_2": ("2 days", "يومين"),
    "days_few": ("{n} days", "{n} أيام"),
    "days_many": ("{n} days", "{n} يومًا"),
    # what the paired phone shows besides the question (design 2.4)
    "phone_tool": ("Tool: {tool} (account: {account})", "الأداة: {tool} (الحساب: {account})"),
    "phone_to": ("To: {who}", "إلى: {who}"),
    "phone_text": ("Full text: {text}", "النص كاملًا: {text}"),
    "phone_device": ("Device {entity}: {name}", "الجهاز {entity}: {name}"),      # round 7: the whole name
    # the house step, fix round 2 (HOUSE-R101): after PHONE_DEVICES of those lines, how many more there would be
    "phone_devices_more": ("More devices, not named here: {n}", "أجهزة أخرى لم تُذكر هنا بأسمائها: {n}"),
    # fix round (M09): the reason is written in English for engineers; the Arabic label says so
    "phone_reason": ("Why I ask: {reason}", "سبب السؤال (بالإنجليزية): {reason}"),
    # fix round (M02): every argument of the call, by name and value
    "phone_arg": ("{field}: {value}", "{field}: {value}"),
    # fix round (M09): the Arabic number forms of the seconds
    "phone_window": ("Answer within {secs}; no answer counts as no.", "أجب خلال {secs}؛ عدم الجواب يعني «لا»."),
    "secs_1": ("1 second", "ثانية واحدة"),
    "secs_2": ("2 seconds", "ثانيتين"),
    "secs_few": ("{n} seconds", "{n} ثوانٍ"),
    "secs_many": ("{n} seconds", "{n} ثانية"),
}

# 3 to 10 as words, the form used with a masculine counted noun (مستلمين، أشخاص)
AR_NUMBER_WORDS = {3: "ثلاثة", 4: "أربعة", 5: "خمسة", 6: "ستة", 7: "سبعة", 8: "ثمانية", 9: "تسعة", 10: "عشرة"}

# and with a feminine one (كاميرات، ستائر)
AR_NUMBER_WORDS_F = {3: "ثلاث", 4: "أربع", 5: "خمس", 6: "ست", 7: "سبع", 8: "ثماني", 9: "تسع", 10: "عشر"}

# the robot's own servers are not named as an account
OWN_SERVERS = ("memory", "mind", "body")
# a known account is spoken by its name in each language; an unknown one keeps its own name (rule 3, P06)
ACCOUNT_NAMES = {
    "mail": ("mail", "البريد"), "gmail": ("gmail", "جيميل"), "whatsapp": ("whatsapp", "واتساب"),
    "calendar": ("calendar", "التقويم"), "shop": ("shop", "المتجر"),
    "homeassistant": ("home assistant", "نظام المنزل"),
}

# P02: today's RECIPIENT_KEYS (session.py) first, then the fields the design adds
# fix round (M05): a file's path is the item, not a recipient (the old code took only the first field, P02 merged them)
RECIPIENT_KEYS = ("to", "recipient", "recipients", "channel", "chat", "email", "phone", "number", "user",
                  "address")
EXTRA_RECIPIENT_KEYS = ("cc", "bcc", "attendees", "invitees", "participants")
CONTENT_KEYS = ("command", "text", "body", "message", "content", "subject", "note", "title", "query")
PATH_KEYS = ("path", "file_path")
ITEM_KEYS = CONTENT_KEYS + ("product_id", "name") + PATH_KEYS
FIRST_WORDS = 8
SERVICE_KEYS = ("service", "action", "domain")   # a generic house call's service fields (never a device)
FIRST_CHARS = 80                          # fix round (M12): at most this many characters of the first words
TOOL_WORDS = 4                            # fix round 2 (round 7: no longer spoken; "a house command" instead)

# The verb table, keyed on a tool name's words read from the end (P07, design 2.1 rule 1). kind: how sentence 1 is
# built; undo: can, cannot, remove_later, days.
VERBS = {
    "send": ("send", "cannot"), "reply": ("send", "cannot"), "forward": ("send", "cannot"), "post": ("send", "cannot"),
    "share": ("share", "cannot"), "delete": ("delete", "cannot"), "remove": ("delete", "cannot"),
    "trash": ("delete", "cannot"),
    "cart": ("cart", "can"), "event": ("event", "invite"), "install": ("skill", "remove_later"),
    "forget": ("forget", "days"),
    "unlock": ("unlock", "can"), "lock": ("lock", "can"), "open": ("open", "can"), "close": ("close", "can"),
    "snapshot": ("camera", "cannot"), "camera": ("camera", "cannot"), "stream": ("camera", "cannot"),
    "turn on": ("turn_on", "can"), "turn off": ("turn_off", "can"), "disarm": ("disarm", "can"),
    "arm": ("arm", "can"),
}
DEVICE_KINDS = ("lock", "lock_on", "unlock", "open", "close", "camera", "turn_on", "turn_off", "arm", "disarm",
                "camera_on", "camera_off", "toggle", "toggle_lock", "script", "scene", "automation", "read_state",
                "list_devices", "unknown_device", "move", "toggle_cover", "toggle_alarm", "unsure",
                "read_all", "read_cameras", "list_cameras", "camera_media", "comfort_call", "read_clock",
                "camera_save")
# fix round (M02, M06): the kinds whose undo class is not the verb table's
KIND_UNDO = {"script": "cannot", "scene": "cannot", "automation": "cannot", "read_state": "none",
             "read_all": "none", "read_cameras": "none", "list_cameras": "none", "read_clock": "none",
             "list_devices": "none", "unknown_device": "cannot", "unsure": "may_open", "move": "can",
             "toggle_cover": "can", "toggle_alarm": "can", "camera_media": "cannot", "comfort_call": "can",
             "camera_save": "cannot"}
# fix round 2 (H3): when a call names several devices, the question says the strictest one's verb ("and N more")
KIND_RANK = ("unsure", "unlock", "disarm", "open", "toggle_lock", "toggle_alarm", "toggle_cover", "camera_off",
             "camera_media", "camera", "camera_save", "camera_on", "move", "unknown_device", "script", "automation",
             "scene",
             "comfort_call", "toggle", "turn_off", "turn_on", "arm", "lock_on", "lock", "close", "read_state")
# Fix round 5 (H6, the lead's wording invariant): when the decision for a house call is the paired phone, the question
# has one of two forms. (a) The NAMED STRICT form: one of these kinds, each a verb that says unlock, disarm, open, or
# view / switch off a camera, used only where the reading proves that is what the call does. (b) The WARNING form: the
# tool's own words or the plain verb, what could be read of the target, and the sentence "this may unlock, disarm or
# open it, and can't be undone from here". No third form, except the two stated below.
PHONE_NAMED_KINDS = ("unlock", "disarm", "open", "toggle_lock", "toggle_alarm", "toggle_cover", "camera",
                     "camera_off", "camera_media", "camera_save")
# The stated exceptions to H6 (1), as data, each with its reason:
PHONE_FORM_EXCEPTIONS = {
    # the lead's exception: a light, climate or media intent by room (V03) that is the phone only because the area
    # rule could not prove that the room holds nothing but comfort devices of that domain; in the house system that
    # intent cannot reach a lock, an alarm, a door or a camera, so it is spoken with its mild verb and the room.
    # Round 7, fix rounds 1 and 2 (N9, N13): only when the call selects by one room of the owner's table or by nothing
    # (no device, device id, area id, label or floor) and holds no security word (_selects_by_room_or_nothing,
    # _security_word); in doubt, the warning
    "room_comfort_intent": "a comfort-domain intent by one room of the table, or by nothing, with no security word",
    # H3 and the fifth review's V13: a provable read changes nothing and is said so ("it changes nothing"); the warning
    # would be untrue. A read needs the phone only when it reads a camera's state, every device's state or the clock.
    "provable_read": ("read_state", "read_all", "read_cameras", "list_cameras", "list_devices", "read_clock"),
}
# H6 (1 a): the kinds whose effect on a device the reading proves; the named strict form is used only when every
# device the call names that is not a comfort row has one of these kinds
PROVED_KINDS = PHONE_NAMED_KINDS + ("lock", "lock_on", "arm", "close", "turn_on", "turn_off", "toggle", "move", "read_state",
                                    "camera_on")
# H6 (2): when the decision is the crown hold (or the phone), the question names the safe verb the reading proved
CROWN_KINDS = ("lock", "lock_on", "arm", "close", "read_state", "list_devices", "turn_on", "turn_off", "toggle")
# the domains whose calls the brain names only from house_rule's reading, never from a guessed verb
NAMED_ONLY_DOMAINS = ("lock", "alarm_control_panel", "camera", "cover", "valve")
# the English word added to a device of these domains when its name lacks it ("the porch camera", "the house alarm")
DOMAIN_WORD = {"camera": "camera", "alarm_control_panel": "alarm", "siren": "siren"}
# fix round 3 (W08): the Arabic word said before a siren's name, whose verb does not carry it ("سأطفئ «hall»")
DOMAIN_WORD_AR = {"siren": "صفارة الإنذار"}
# round 7 (S06): the kind noun said with a device that has no row in the owner's table, whose id words lack it ("the
# porch light", not "the porch"); only the domains whose noun is plain. English after the words; Arabic before the
# quoted words, in construct ("ضوء «porch»"). The second set: the id words that already say the kind.
KIND_NOUN = {
    "lock": ("lock", "قفل", {"lock", "locks", "door", "doors", "gate", "deadbolt"}),
    "light": ("light", "ضوء", {"light", "lights", "lamp", "lamps", "bulb", "bulbs"}),
    "fan": ("fan", "مروحة", {"fan", "fans"}),
    "switch": ("switch", "مفتاح", {"switch", "switches", "plug", "socket", "outlet"}),
    "climate": ("thermostat", "منظّم الحرارة", {"thermostat", "heating", "heater", "ac", "aircon", "climate"}),
    "media_player": ("player", "مشغّل الوسائط", {"player", "speaker", "tv", "television", "radio"}),
    "valve": ("valve", "صمام", {"valve", "valves"}),
}
# the Arabic verbs that already carry the lock's noun ("سأفتح قفل «side»"); "سأقفل «side»" needs none
KIND_NOUN_AR_SKIP = {"lock": ("lock", "unlock", "toggle_lock")}
# round 7 (decision 15): a spoken name is at most this many characters, cut at a word boundary, keeping a trailing
# number ("Big living room ceiling light 2" -> "Big living room ceiling 2"); the phone shows the whole name
NAME_CHARS = 24
# round 7 (R04): the Arabic keeps the whole Latin name up to this many words, else the first 3 and a trailing number
# (the same cap holds for every spoken name, in both languages)
AR_LATIN_WORDS = 4
# round 7 (decision 15; fix round 1, N11): the warning form's length for device names of up to NAME_CHARS characters.
# Naming the right device comes first (N8): a whole name said because its short form is another row's may go over it
WARNING_WORDS = 30
# the house step, fix round 2 (HOUSE-R101): at most this many lines with a device's whole name on the phone
PHONE_DEVICES = house_reach.NAMED
# an entry that needs another word of the tool name, so that no verb is promised that the tool does not do
# ("remove_from_cart" is not "add to the cart", "delete_event" is not "create an event")
NEEDS_WORD = {"cart": {"add", "put"}, "event": {"create", "add", "new", "schedule", "invite"}}
# the house servers (policy_defaults.json house_controls.patterns); a device verb is used only for a house call.
# Fix round 3 (W05): the same test as the policy's (house_rule.is_house_call), the server's name in any case
_HOUSE_PATTERNS: list = []


def house_patterns() -> tuple:
    if not _HOUSE_PATTERNS:
        try:
            from ..paths import load_data
            _HOUSE_PATTERNS.extend(load_data("policy_defaults.json")["house_controls"]["patterns"])
        except Exception:  # noqa: BLE001 - the text never fails; these are the file's patterns
            _HOUSE_PATTERNS.extend(("mcp__homeassistant__*", "mcp__home_assistant__*", "mcp__home__*",
                                    "mcp__hass__*", "mcp__ha__*"))
    return tuple(_HOUSE_PATTERNS)
_ARABIC = re.compile(r"[\u0600-\u06FF]")
_LATIN = re.compile(r"[A-Za-z]")
_ENTITY = re.compile(r"\b([a-z_]+)\.([a-z0-9_]+)\b")


def t(key: str, lang: str = "en", **kw) -> str:
    en, ar = TEXT[key]
    s = ar if lang == "ar" else en
    return s.format(**kw) if kw else s


def placeholders(s: str) -> set:
    return set(re.findall(r"\{(\w+)\}", s))


# ------------------------------------------------------------------ the language rule (design 2.2, P09)

_QUOTED = re.compile(r"«[^»]*»|\"[^\"]*\"|“[^”]*”|(?<!\w)'[^']+'(?!\w)")


def _counts(text: str) -> tuple[int, int]:
    """(Arabic words, Latin words) outside quotation marks."""
    bare = _QUOTED.sub(" ", text or "")
    toks = bare.split()
    return sum(1 for w in toks if _ARABIC.search(w)), sum(1 for w in toks if _LATIN.search(w))


def speech_language(text: str, previous: str | None = None) -> str:
    """'en' or 'ar' for the question asked after this heard text; deterministic, no model call.
    Words inside quotation marks are not counted (P09). With no earlier language the side with more words wins, a
    tie or no letters gives English (the product default). With an earlier language: an Arabic conversation stays
    Arabic while the sentence has an Arabic word outside quotes (P09: "شغل living room light"); otherwise the other
    side takes over only with at least 2 words and more words than the current side, so a one-word answer ("ok",
    "تمام") never flips a conversation."""
    ar, lat = _counts(text)
    if previous not in ("en", "ar"):
        return "ar" if ar > lat else "en"
    if previous == "ar":
        if ar >= 1:
            return "ar"
        return "en" if lat >= 2 else "ar"
    return "ar" if (ar >= 2 and ar > lat) else "en"


# ------------------------------------------------------------------ the parts of the question

def _words_of(name: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", spaced).lower()
    return [w for w in re.split(r"[_\-.\s]+", spaced) if w]


def tool_parts(tool_name: str) -> tuple[str, str]:
    """(server, short tool name); server is '' for a built-in tool."""
    parts = tool_name.split("__")
    if tool_name.startswith("mcp__") and len(parts) >= 3:
        return parts[1], parts[-1]
    return "", parts[-1]


def verb_of(short: str) -> tuple[str, str] | None:
    """(kind, undo class) from the tool name's words read from the end; None for a tool with no entry."""
    ws = _words_of(short)
    for i in range(len(ws) - 1, -1, -1):
        for key in ((f"{ws[i - 1]} {ws[i]}",) if i >= 1 else ()) + (ws[i],):
            v = VERBS.get(key)
            if v and (v[0] not in NEEDS_WORD or NEEDS_WORD[v[0]] & set(ws)):
                return v
    return None


def _flat(v) -> list[str]:
    if v is None or isinstance(v, bool):
        return []
    if isinstance(v, str):
        return [p.strip() for p in re.split(r"[,;]", v) if p.strip()]
    if isinstance(v, (int, float)):
        return [str(v)]
    if isinstance(v, dict):
        for k in ("email", "address", "name", "id", "phone", "number"):
            if v.get(k):
                return _flat(v[k])
        return []
    if isinstance(v, (list, tuple)):
        out = []
        for x in v:
            out += _flat(x)
        return out
    return [str(v)]


def recipients(args: dict) -> list[str]:
    """Every recipient a call names, in field order (P02), split on commas and semicolons, without duplicates."""
    out: list[str] = []
    for k in RECIPIENT_KEYS + EXTRA_RECIPIENT_KEYS:
        for r in _flat((args or {}).get(k)):
            if r not in out:
                out.append(r)
    return out


def item_text(args: dict) -> str:
    v = next(((k, args[k]) for k in ITEM_KEYS if isinstance((args or {}).get(k), str) and args[k].strip()), None)
    if v is None:
        return ""
    k, text = v
    if k in PATH_KEYS:                    # fix round (M05): a file is spoken by its name; the phone shows the path
        return re.split(r"[\\/]", text.strip().rstrip("/\\"))[-1] or text.strip()
    return text


def full_texts(args: dict) -> list[str]:
    return [f"{k}: {args[k]}" for k in ITEM_KEYS if isinstance((args or {}).get(k), str) and args[k].strip()]


def first_words(text: str) -> str:
    words = str(text).split()
    out = " ".join(words[:FIRST_WORDS])
    cut = len(words) > FIRST_WORDS
    if len(out) > FIRST_CHARS:            # fix round (M12): one long token is not read whole
        out, cut = out[:FIRST_CHARS].rstrip(), True
    return out + (" ..." if cut else "")


def account_name(server: str, lang: str) -> str:
    if server.lower() in ACCOUNT_NAMES:
        return ACCOUNT_NAMES[server.lower()][1 if lang == "ar" else 0]
    return " ".join(_words_of(server)) if lang != "ar" else server


def _count_phrase(n: int, lang: str, prefix: str) -> str:
    if n <= 0:
        return ""
    if n == 1:
        return t(f"{prefix}_1", lang)
    if n == 2:
        return t(f"{prefix}_2", lang)
    if n <= 10:
        return t(f"{prefix}_few", lang, n=AR_NUMBER_WORDS[n] if lang == "ar" else n)
    return t(f"{prefix}_many", lang, n=n)


def spoken_recipient(r: str, lang: str) -> str:
    r = str(r)[:60]
    if lang == "ar" and "@" in r:
        return r.split("@", 1)[0]          # an address is spoken by its local part in Arabic; the phone shows it whole
    return r


def days_phrase(days: int, lang: str) -> str:
    d = int(days)
    if d == 1:
        return t("days_1", lang)
    if d == 2:
        return t("days_2", lang)
    return t("days_few" if d <= 10 else "days_many", lang, n=d)


def _entities(args: dict) -> list[str]:
    texts: list[str] = []

    def walk(v, depth=0, key=""):
        if depth > 6:
            return
        if isinstance(v, str):
            # round 7, house step fix round 1 (H7-03, H7-08): as house_rule.read_call reads it, an id in a name field is
            # a device only when the whole text is that id, and one in a room field never is
            if key in house_rule.AREA_KEYS or (key in house_rule.DEVICE_NAME_KEYS
                                               and not _ENTITY.fullmatch(v.strip().lower())):
                return
            texts.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                if depth == 0 and k in SERVICE_KEYS:
                    continue              # fix round (M02): "lock.unlock" is a service, not a device
                walk(x, depth + 1, str(k).strip().lower())
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x, depth + 1, key)
    walk(args or {})
    return list(dict.fromkeys(m.group(0) for s in texts for m in _ENTITY.finditer(s)))


def _named_entity(args: dict, names: dict | None) -> str | None:
    """The one row of the owner's table a call names by name or area (as policy._resolve_entities), else None."""
    for key in ("name", "area", "device", "entity_name", "room"):
        v = (args or {}).get(key)
        if not isinstance(v, str) or "." in v:
            continue
        want = v.strip().lower()
        rows = [e for e, r in (names or {}).items()
                if isinstance(r, dict) and want in (str(r.get("name", "")).lower(), str(r.get("area", "")).lower())]
        if len(rows) == 1:
            return rows[0]
    return None


def _guess(short: str, service: str) -> str | None:
    """The first fix round's guess from the tool's words, for a device outside NAMED_ONLY_DOMAINS (a light, a switch,
    a scene, a script) or for a call that names no device. It never guesses a read (fix round 2, Y01): only
    house_rule's provable read is spoken as "it changes nothing"."""
    ws = set(_words_of(service) if service else _words_of(short))
    v = verb_of(service) if service else verb_of(short)
    kind = v[0] if v else None
    if kind is None:
        if "toggle" in ws:
            kind = "toggle"
        elif ws & {"trigger", "run", "activate", "apply"}:
            kind = "turn_on"
    return kind if kind in DEVICE_KINDS else None


def _all(vals, ok) -> bool:
    return bool(vals) and all(ok(v) for v in vals)


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _kind_for(r, domain: str, short: str, service: str, entity: str | None = None, names: dict | None = None) -> str:
    """Fix round 2 (H3): the spoken kind of a house call for one device of this domain ("" when unknown).
    Fix round 3 (W01): a domain or device-class field that is not the device's own (a lamp named with "domain: lock")
    makes the call one the brain cannot name, whatever the device: "unsure", with the warning."""
    op, vals = r.op, r.values
    if entity and not house_rule.fields_fit(r, entity, (names or {}).get(entity)):
        return "unsure"
    if op == "read":
        return "camera" if domain in house_rule.CAMERA_DOMAINS else "read_state"     # fix round 8 (S02): image
    if domain in NAMED_ONLY_DOMAINS and any(g not in ("homeassistant", domain) for g in r.domains):
        return "unsure"                  # a domain field that is not this device's: the call cannot be named
    if op == "other" and domain in NAMED_ONLY_DOMAINS and not r.unreadable:
        # a tool whose own words say unlock, disarm, open or camera is spoken so (the dangerous direction only:
        # a safe verb such as lock or close is never taken from a guess)
        g = _guess(short, service)
        if g in ("unlock", "disarm", "open") or (g == "camera" and domain == "camera"):
            return "unlock" if (g == "open" and domain == "lock") else g
    if domain == "lock":
        if op == "on":
            return "lock_on"             # round 7 (U3-22): the generic switch-on, spoken with its own words
        if op == "lock" or (op == "state" and _all(vals, lambda v: v == "locked")):
            return "lock"
        if op in ("unlock", "open", "off") or (op == "state" and _all(vals, lambda v: v == "unlocked")):
            return "unlock"
        return "toggle_lock" if op == "toggle" else "unsure"
    if domain == "alarm_control_panel":
        if op == "arm" or (op == "state" and _all(vals, lambda v: v in house_rule.ARMED_STATES)):
            return "arm"
        if op in ("disarm", "off") or (op == "state" and _all(vals, lambda v: v == "disarmed")):
            return "disarm"
        return "toggle_alarm" if op == "toggle" else "unsure"
    if domain in ("cover", "valve"):
        if (op in ("close", "off") or (op == "state" and _all(vals, lambda v: v == "closed"))
                or (op == "position" and _all(vals, lambda v: _number(v) and v == house_rule.CLOSED_POSITION))):
            return "close"
        if (op in ("open", "on") or (op == "state" and _all(vals, lambda v: v == "open"))
                or (op == "position" and _all(vals, lambda v: _number(v) and v == 100))):
            return "open"
        if op == "position" and len(vals) == 1 and _number(vals[0]) and 0 < vals[0] < 100:
            return "move"
        return "toggle_cover" if op == "toggle" else "unsure"
    if domain == "camera":
        if op in ("on", "off"):
            return "camera_" + op
        if op == "view":
            # fix round 6 (U04): the snapshot saves a picture to a file; play_stream shows the camera on a player
            return "camera_save" if house_rule.is_snapshot(short, service) else "camera"
        if r.unreadable:
            return "unsure"              # fix round 4 (V05): a call it cannot read is never "I'll show"
        return "camera" if _guess(short, service) == "camera" else "unsure"
    # any other domain (or none known)
    if op in ("on", "off", "toggle") and domain and domain not in house_rule.GENERIC_DOMAINS \
            and domain not in house_rule.PLAIN_SWITCH_DOMAINS and domain != "siren":
        return "unknown_device"          # fix round 5 (H6): a select, a number ... has no plain switch
    if op == "on":
        return domain if domain in ("script", "scene", "automation") else "turn_on"
    if op in ("off", "toggle") and domain in house_rule.GENERIC_DOMAINS:
        return "unknown_device"          # fix round 5 (H6): a scene or script switched off is no proved effect
    if op in ("off", "toggle"):
        return {"off": "turn_off", "toggle": "toggle"}[op]
    if op in ("lock", "unlock", "open", "close", "arm", "disarm"):
        # fix round 5 (H6): a lock, open or arm service on a device of another domain does nothing the brain can
        # prove (a lock service acts on locks only): the tool's own words and the warning, never a promised verb
        return "unknown_device" if domain else op
    if op == "position" and len(vals) == 1 and _number(vals[0]) and not domain:
        return "move"
    if op in ("state", "position"):
        return "unknown_device"          # a write, never spoken as a read (Y01)
    if op == "setting":
        return "comfort_call"            # fix round 4: a setting of a light, a thermostat, a fan or a media player
    if r.unreadable:
        return "unsure"                  # fix round 4 (H5 (2)): a call it cannot read gets the warning question
    g = _guess(short, service)
    if g == "turn_on" and domain in ("script", "scene", "automation"):
        return domain
    if g in (None, "camera", "camera_on", "camera_off", "read_state", "list_devices"):
        return "unknown_device"
    return g


def house_kind(short: str, args: dict, names: dict | None) -> tuple[str, str] | None:
    """(kind, undo) of a house call; see house_call."""
    hc = house_call(short, args, names)
    return None if hc is None else hc[:2]


def house_call(short: str, args: dict, names: dict | None):
    """Fix round 2 (house commands, H3): (kind, undo, entity, others, figure, place) of a house call, read with
    house_rule.read_call, the same reading the policy decides on: "it changes nothing" only for a provable read; the
    plain verb for a call the brain can name (a position call on a cover is open, close or "move to N%"; "on", "off"
    and "toggle" in an action field are the service; the domain is the device's when the call gives the house
    system's generic one); for several devices the strictest one's verb, with the number of the others; for a lock,
    alarm panel, camera or door the brain cannot name, "unsure" (the tool's own words and a plain warning). None when
    nothing is known (the unknown-tool sentence).
    Fix round 3: a call by area, or one that names no device, is spoken by its area or as "every house device it
    reaches", never by one row of the table (W01, W02); a switch on, off or toggle the brain cannot place carries the
    warning (W03); a read that names no device reads every device's state, and a read or list of the cameras says
    so (W04); `place` is "area:<name>", "any" or None."""
    args = args or {}
    r = house_rule.read_call(short, args, names)
    service = args.get("service") or args.get("action") or ""
    service = service.split(".", 1)[-1] if isinstance(service, str) else ""
    cameras = any(c in r.domains or c in r.device_classes for c in house_rule.CAMERA_DOMAINS)   # S02: image too
    if r.camera_media:
        # fix round 4 (V04): a camera's picture played on a media player is viewing a camera
        players = [e for e in r.entities if house_rule.domain_of(e) == "media_player"]
        ent = players[0] if players else None
        return "camera_media", _undo_of("camera_media"), ent, max(len(players) - 1, 0), None, \
            (None if ent else "any")
    if r.op == "list":
        return ("list_cameras" if cameras else "list_devices"), "none", None, 0, None, None
    if r.op == "clock":
        return "read_clock", "none", None, 0, None, None      # fix round 5 (V13)
    # fix round 5 (V09): a device NAMED beside an area is kept (it was dropped, and the area's domain field then
    # passed for proof that only lights are reached); the rows an area matched are not devices named
    devices = list(r.entities) if r.areas else r.devices
    place = _place(args, r)
    if not devices:
        given = r.domain_filter          # fix round 4 (V03): the domain fields, else the domains the tool fixes
        domain = given[0] if len(set(given)) == 1 else ""
        comfort_only = (bool(given) and set(given) <= set(house_rule.COMFORT_FILTER_DOMAINS)
                        and not r.device_classes and not r.unreadable)
        if r.op == "read":
            kind = "read_cameras" if cameras else ("read_state" if place != "any" else "read_all")
        elif comfort_only:
            # fix round 4 (V03): a call the brain reads in full that can reach only lights, thermostats, fans or
            # media players carries no "may unlock" warning
            kind = _kind_for(r, given[0], short, service)
            if kind in ("turn_on", "turn_off", "toggle", "comfort_call"):
                if not _selects_by_room_or_nothing(args, r, names) or _security_word(short, args):
                    # round 7, fix rounds 1 and 2 (N9, N13): a device the table does not hold is named, the call selects
                    # by a device id, an area id, a label or a floor, no row is recorded in that room, or a security
                    # word stands in the call ("front door camera" as search words): never the mild form
                    return kind, "may_open", None, 0, None, place
                return kind, _undo_of(kind), None, 0, None, place, "room_comfort_intent"
            kind = "unsure"
        elif domain in house_rule.COMFORT_FILTER_DOMAINS and not r.device_classes:
            kind = _kind_for(r, domain, short, service)
            if kind in ("turn_on", "turn_off", "toggle"):
                return kind, "may_open", None, 0, None, place   # W03: the devices it reaches are not all known
            kind = "unsure"              # no safe verb when no single device is named
        elif domain in NAMED_ONLY_DOMAINS:
            kind = _kind_for(r, domain, short, service)
            if kind not in ("unlock", "disarm", "open"):
                kind = "unsure"          # no single device named: it may reach any of them, so no safe verb
        elif domain == "script" and service and service not in ("turn_on", "turn_off", "toggle", "reload") \
                and not r.unreadable:
            return "script", _undo_of("script"), f"script.{service}", 0, None, None     # W08: script.<id> runs
        elif r.op == "other" and not domain and not r.unreadable:
            kind = _guess(short, service)
            if kind in ("turn_on", "turn_off", "toggle"):
                return kind, "may_open", None, 0, None, place   # W03: a switch it cannot place may unlock or open
            if kind is None and place == "any":
                return None
            if kind in ("camera", "camera_on", "camera_off", "read_state", "list_devices") and place == "any":
                kind = "unknown_device"
            elif kind not in ("unlock", "disarm", "open"):
                kind = "unsure"          # no safe verb from a guess; an area or a name may reach a lock or a gate
        else:
            # W03: on, off or toggle with no device placed is spoken by its verb with the warning; a position, a
            # state or anything else, as the tool's own words with the warning
            if r.op in ("on", "off", "toggle") and not r.unreadable:
                return {"on": "turn_on", "off": "turn_off", "toggle": "toggle"}[r.op], "may_open", None, 0, None, place
            kind = "unsure"
        return kind, _undo_of(kind), None, 0, _figure(r, kind), place
    kinds = [(_kind_for(r, e.split(".", 1)[0], short, service, e, names), e) for e in devices]
    rank = {k: i for i, k in enumerate(KIND_RANK)}
    # fix round 5 (H6 (2)): a device that is not a comfort row leads; among those, the strictest verb
    kind, ent = min(kinds, key=lambda ke: (_row_comfort(ke[1], names), rank.get(ke[0], len(rank))))
    # fix round 4 (H5): it also selects devices by area id, floor, label ...; fix round 5 (V09): or by an area beside
    # the devices it names
    more = "unseen" if (r.unseen or r.wide or r.areas) else None
    if r.unresolved and kind in ("turn_on", "turn_off", "toggle", "comfort_call"):
        return kind, "may_open", ent, len(devices) - 1, None, more        # W03: not every device it reaches is known
    if r.unresolved and kind in ("unknown_device", "lock", "lock_on", "arm", "close", "move", "read_state", "scene", "script",
                                 "automation"):
        kind = "unsure"                  # W03: not every device it reaches is known
    undo = _undo_of(kind)
    if any(k not in PROVED_KINDS for k, e in kinds if not _row_comfort(e, names)):
        undo = "may_open"                # fix round 5 (H6): an effect the reading cannot prove on a device that is not
        #                                  comfort: the warning, whatever verb leads
    if more == "unseen":
        undo = "may_open"                # fix round 4 (H5): it may reach devices the brain cannot see
    if kind == "scene" and not _sets_only_comfort(ent, names):
        undo = "may_open"                # fix round 4 (V05): a scene that may set a lock, an alarm, a cover
    return kind, undo, ent, len(devices) - 1, _figure(r, kind), more


def _call_texts(v, out: list, depth: int = 0) -> list:
    """Every text of a call's arguments, keys included."""
    if isinstance(v, str):
        out.append(v)
    elif depth > house_rule.MAX_DEPTH:
        return out
    elif isinstance(v, dict):
        for k, x in v.items():
            out.append(str(k))
            _call_texts(x, out, depth + 1)
    elif isinstance(v, (list, tuple)):
        for x in v:
            _call_texts(x, out, depth + 1)
    return out


def _selects_by_room_or_nothing(args, r, names: dict | None) -> bool:
    """Round 7, fix round 2 (N13): the call selects by one room that a row of the owner's table records, or it selects
    nothing at all: no name, no device id, area id, label or floor, no pattern. (Two rooms: the question would say only
    one of them, so the warning.)"""
    rooms = set(r.areas)
    return (not r.unseen and not r.wide and len(rooms) <= 1 and not _names_a_device(args, r)
            and all(house_rule.area_reach([x], [], names)[0] for x in rooms))


def _names_a_device(args, r, depth: int = 0) -> bool:
    """Round 7, fix round 1 (N9): a name or device field, at any depth, holds something that is not an area the call
    was read to select by (a value that is not a text counts as a device: in doubt, the warning)."""
    if depth > house_rule.MAX_DEPTH:
        return True
    if isinstance(args, dict):
        for k, v in args.items():
            if str(k).strip().lower() in house_rule.DEVICE_NAME_KEYS and v not in (None, "", [], {}):
                for x in (v if isinstance(v, (list, tuple)) else [v]):
                    if not isinstance(x, str) or (x.strip() and x.strip().lower() not in r.areas):
                        return True
            if _names_a_device(v, r, depth + 1):
                return True
    elif isinstance(args, (list, tuple)):
        return any(_names_a_device(x, r, depth + 1) for x in args)
    return False


def _security_word(short: str, args) -> bool:
    """Round 7, fix round 1 (N9): a word that makes the policy treat a call as one on a security device stands in the
    tool's name or in the arguments: the policy's own word lists, the [house] line's, and the camera words and systems'
    names of house_rule. Used for the wording only; the policy decides by itself."""
    from .house_line import SECURITY_WORDS, SECURITY_WORDS_AR
    listed, phrases = _policy_words()
    words = listed | set(SECURITY_WORDS)
    for tx in _call_texts(args, [short]):
        norm = unicodedata.normalize("NFKC", tx)
        ws = set(house_rule.words_of(norm)) | set(re.split(r"[\W_]+", norm.casefold()))
        if ws & words or any(p in norm.lower() or p in "_".join(house_rule.words_of(norm)) for p in phrases) \
                or any(w in norm for w in SECURITY_WORDS_AR) or house_rule._camera_word(norm):
            return True
    return False


_POLICY_WORDS: list = []


def _policy_words() -> tuple[set, tuple]:
    if not _POLICY_WORDS:
        from ..paths import load_data
        from ..policy import PHONE_ONLY_WORDS
        hc = load_data("policy_defaults.json")["house_controls"]
        _POLICY_WORDS.append((set(hc["security_words"]) | set(PHONE_ONLY_WORDS), tuple(hc["security_phrases"])))
    return _POLICY_WORDS[0]


def _only_comfort_rows(short: str, args: dict, names: dict | None) -> bool:
    """Round 7, fix round 1 (N9): every device the call reaches is a comfort row of the owner's table, all of them are
    known, and no security word stands in the call: the only house call (beside the room intent) that may be said to
    be undoable."""
    r = house_rule.read_call(short, args, names)
    return (bool(r.entities) and all(_row_comfort(e, names) for e in r.devices)
            and not (r.unresolved or r.unseen or r.wide or r.areas or r.camera_media)
            and not _security_word(short, args))


def _row_comfort(entity: str, names: dict | None) -> bool:
    """Fix round 5: True for a row the owner's table classes comfort whose domain cannot unlock, disarm or open (as the
    policy's entity_class reads it: a cover only of a comfort class, a scene only when it sets comfort rows only)."""
    row = (names or {}).get(entity) or {}
    d = house_rule.domain_of(entity)
    if str(row.get("class", "")).lower() != "comfort":
        return False
    if d in house_rule.COLLECTIONS:
        return _sets_only_comfort(entity, names)
    if d == "cover":
        return str(row.get("device_class") or "") in house_rule.COMFORT_COVER_CLASSES
    return d not in house_rule.STRICT_DOMAINS and d not in house_rule.GENERIC_DOMAINS


def phone_form(kind: str, undo: str, exception: str | None = None) -> str:
    """Fix round 5 (H6 (1)): "named", "warning" or the name of a stated exception, for a question whose decision is the
    paired phone; "" when it would be none of them (the caller then adds the warning)."""
    if kind in PHONE_NAMED_KINDS:
        return "named"
    if undo == "may_open":
        return "warning"
    if kind in PHONE_FORM_EXCEPTIONS["provable_read"]:
        return "provable_read"
    if exception == "room_comfort_intent":
        return exception
    return ""


def _sets_only_comfort(entity: str | None, names: dict | None) -> bool:
    """Fix round 4 (V05): True only for a scene whose row is comfort and lists devices that are all comfort rows of
    a domain that cannot unlock, disarm or open (a light, a thermostat, a fan, a media player, a plug, a comfort
    blind)."""
    if not entity:
        return False
    names = names or {}
    row = names.get(entity) or {}
    if house_rule.domain_of(entity) not in house_rule.COLLECTIONS or str(row.get("class", "")).lower() != "comfort":
        return False
    devs = row.get("devices") or []
    if not devs or not isinstance(devs, list):
        return False
    for x in devs:
        xr = names.get(str(x)) or {}
        xd = house_rule.domain_of(str(x))
        if str(xr.get("class", "")).lower() != "comfort":
            return False
        if xd in house_rule.GENERIC_DOMAINS or (xd in house_rule.STRICT_DOMAINS and not (
                xd == "cover" and str(xr.get("device_class") or "") in house_rule.COMFORT_COVER_CLASSES)):
            return False
    return True


def _place(args: dict, r) -> str | None:
    """How a call with no device placed is spoken: by its area ("area:<name>"), by a name the table does not know
    (None: the name is spoken), or as every device it reaches ("any": no name, no area, or "all")."""
    for k in house_rule.AREA_KEYS + house_rule.DEVICE_NAME_KEYS:
        v = args.get(k)
        if isinstance(v, str) and v.strip() and v.strip().lower() in r.areas:
            return "area:" + v.strip()
    rooms = [a for a in r.areas if str(a).strip()]      # an empty room is no room (M7-2R05)
    if rooms:
        return "area:" + str(rooms[0])        # an area given inside a target or data field
    for k in ("name", "device", "area", "room"):
        v = args.get(k)
        if isinstance(v, str) and v.strip():
            return None
    return "any"


def _figure(r, kind):
    return r.values[0] if kind == "move" and r.values else None


def _is_number(w: str) -> bool:
    return bool(re.fullmatch(r"\d+[a-z]?", w, re.IGNORECASE))


@lru_cache(maxsize=16384)
def spoken_name(name, max_words: int = AR_LATIN_WORDS) -> str:
    """Round 7 (decision 15, U3-02): the short form of a device or area name: at most NAME_CHARS characters, cut at a word
    boundary (never mid-word), keeping a trailing number; one word longer than that is cut at NAME_CHARS; and at most
    `max_words` words (the first ones and a trailing number). The phone shows the whole name. The short form is only
    spoken when it is no other row's name (fix round 1, N8: _name_to_say)."""
    words = str(name or "").split()
    whole = " ".join(words)
    if len(whole) <= NAME_CHARS:
        return _first_words_of(whole, max_words)
    tail = [words[-1]] if len(words) > 1 and _is_number(words[-1]) else []
    room = NAME_CHARS - (len(tail[0]) + 1 if tail else 0)
    kept: list[str] = []
    for w in words[:len(words) - len(tail)]:
        if len(" ".join(kept + [w])) > room:
            break
        kept.append(w)
    if not kept:
        return whole[:NAME_CHARS]
    return _first_words_of(" ".join(kept + tail), max_words)


def _first_words_of(name: str, max_words: int = AR_LATIN_WORDS) -> str:
    """Round 7 (R04): all the words of a name up to `max_words`, else the first ones (one fewer) and a trailing
    number."""
    words = name.split()
    if len(words) <= max_words:
        return " ".join(words)
    tail = [words[-1]] if _is_number(words[-1]) else []
    return " ".join(words[:max_words - 1] + tail)


# ---- round 7, fix round 1 (N8): the name said points at one row of the owner's table

@lru_cache(maxsize=16384)
def _fold_name(text) -> str:
    """A name as it is heard: any letter case, spacing, punctuation, vowel mark, letter form or digit form (fix round 2,
    N15: "Lamp 2" and "Lamp ٢" are one name)."""
    text = str(text or "")
    if text.isascii():                  # nothing to fold but case, spacing and punctuation
        return " ".join(w for w in re.split(r"[\W_]+", text.casefold()) if w)
    norm = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c
                   for c in unicodedata.normalize("NFKD", text).casefold()
                   if c != "\u0640" and unicodedata.category(c) not in ("Mn", "Cf"))
    return " ".join(w for w in re.split(r"[\W_]+", norm) if w)


def _row_names(entity: str, row) -> list[str]:
    """Every name a row is known by: the owner's name and its aliases, else the entity's words."""
    row = row if isinstance(row, dict) else {}
    out = [row.get("name")]
    for k in ("alias", "aliases"):
        v = row.get(k)
        out += list(v) if isinstance(v, (list, tuple)) else [v]
    out = [" ".join(str(x).split()) for x in out if x and str(x).strip()]
    return out or [_entity_words(entity)]


def _entity_words(entity: str) -> str:
    return " ".join(w for w in entity.split(".", 1)[-1].split("_") if w)


def _dress(entity: str, name: str, kind: str, lang: str, bare: bool, own: bool) -> tuple[str, str]:
    """(the Arabic noun said before the name, the name with the words the question adds to it or leaves out)."""
    domain = entity.split(".", 1)[0]
    ar_word = DOMAIN_WORD_AR.get(domain, "") if lang == "ar" else ""
    if own:                              # fix round 4 (V05): the row's own name in both languages (Arabic: quoted)
        if ar_word and len(name.split()) > 1 and name.split()[-1].lower() == domain:
            name = " ".join(name.split()[:-1])          # "صفارة الإنذار «Hall»", not «Hall siren»
    else:
        noun = KIND_NOUN.get(domain)
        if noun and not (set(name.lower().split()) & noun[2]):
            if lang != "ar":
                name += " " + noun[0]                   # round 7 (S06): "the porch light"
            elif kind not in KIND_NOUN_AR_SKIP.get(domain, ()) and not ar_word:
                ar_word = noun[1]
    extra = DOMAIN_WORD.get(domain)
    if lang != "ar" and extra and kind != "camera" and extra not in name.lower().split():
        name += " " + extra
    if bare and lang != "ar" and kind in ("script", "scene", "automation"):
        parts = name.split()
        if len(parts) > 1 and parts[-1].lower() == kind:
            name = " ".join(parts[:-1])                 # "Away scene" -> "the Away scene", not "Away scene scene"
    return ar_word, name


class _Forms:
    """Folded forms of names, sorted, each with the row (or the area) it belongs to: a question looks one up instead of
    walking the table (fix round 2 of the house step, HOUSE-R101)."""

    __slots__ = ("sorted",)

    def __init__(self, pairs):
        self.sorted = sorted(set(pairs))

    def owned(self, text: str, whole: bool, but) -> bool:
        """A form of somebody not in `but` is this text (`whole`), or begins with it."""
        at = bisect.bisect_left(self.sorted, (text,))
        while at < len(self.sorted):
            form, owner = self.sorted[at]
            if form != text if whole else not form.startswith(text):
                return False
            if owner not in but:
                return True
            at += 1
        return False


def _points_elsewhere(short: str, full: str, lists, but) -> bool:
    """The short form is another name, or the beginning of one (at a word boundary; anywhere when the short form was
    itself cut inside a word). `lists`: the _Forms of the names; `but`: whose names do not count."""
    f = _fold_name(short)
    if not f:
        return any(x.owned("", False, but) for x in lists)
    in_word = short.split()[-1] not in full.split()
    return any(x.owned(f, True, but) or x.owned(f if in_word else f + " ", False, but) for x in lists)


class _Names:
    """The names of the rows as one kind of question says them: `whole` {folded whole name: rows}, `forms[words]` the
    whole and the short names together, `starts` the whole names alone."""

    __slots__ = ("whole", "forms", "starts")

    def __init__(self, names, words, said=None, pause=None):
        self.whole: dict[str, list] = {}
        fulls, usual, shorter = [], [], {w: [] for w in words if w != AR_LATIN_WORDS}
        for n, (e, row) in enumerate((names or {}).items()):
            if pause and n % 25 == 0:
                pause()
            own = bool(isinstance(row, dict) and str(row.get("name") or "").strip())

            def folds(x):
                return {_fold_name(x), _fold_name(said(e, x, own))} if said else {_fold_name(x)}
            for nm in _row_names(e, row):
                for f in folds(nm):
                    fulls.append((f, e))
                    self.whole.setdefault(f, []).append(e)
                usual += [(f, e) for f in folds(spoken_name(nm))]
                for w, out in shorter.items():
                    out += [(f, e) for f in folds(spoken_name(nm, w))]
        base = _Forms(fulls + usual)
        self.forms = {w: [base] + ([_Forms(shorter[w])] if w in shorter else []) for w in words}
        self.starts = _Forms([(f + " ", e) for f, e in fulls])


class Spoken:
    """What the text of a question needs of the owner's table. Of a HouseTable it is built whole by the loader's thread
    (build); of any other dict each part is worked out where a question first needs it, for that question alone."""

    WORDS = (AR_LATIN_WORDS, AR_LATIN_WORDS - 1)

    def __init__(self, names):
        self.names = names or {}
        self._parts: dict = {}

    @staticmethod
    def of(names) -> "Spoken":
        return getattr(names, "spoken", None) or Spoken(names)

    def build(self, pause=None) -> "Spoken":
        for lang, bare, kind in (("en", False, ""), ("en", False, "camera"), ("en", True, "script"), ("en", True, "scene"),
                                 ("en", True, "automation"), ("ar", False, "")):
            self.dressed(kind, lang, bare, pause)
        self.plain(pause)
        self.areas()
        for e in self.names:
            self.phone(e)
        return self

    def dressed(self, kind: str, lang: str, bare: bool, pause=None) -> _Names:
        """The names with the words this question adds to them or leaves out (_dress): it hangs on no more than this."""
        key = ("ar",) if lang == "ar" else ("en", kind if kind == "camera" or bare and kind in _BARE_KINDS else "")
        if key not in self._parts:
            self._parts[key] = _Names(self.names, self.WORDS, lambda e, x, own: _dress(e, x, kind, lang, bare, own)[1], pause)
        return self._parts[key]

    def plain(self, pause=None) -> _Names:
        if "plain" not in self._parts:
            self._parts["plain"] = _Names(self.names, self.WORDS, None, pause)
        return self._parts["plain"]

    def areas(self) -> dict:
        if "areas" not in self._parts:
            rooms = {" ".join(str(r.get("area") or "").split()) for r in self.names.values() if isinstance(r, dict)} - {""}
            self._parts["areas"] = {w: [_Forms((_fold_name(x), _fold_name(a)) for a in rooms
                                               for x in (a, spoken_name(a), spoken_name(a, w)))] for w in self.WORDS}
        return self._parts["areas"]

    def phone(self, entity: str) -> tuple[str, bool, bool]:
        """(the row's whole name, the phone always shows it, only when the question does not hold it): it is shortened in
        speech, or (N8) another row has the same name."""
        row = self.names.get(entity) or {}
        full = " ".join(str(row.get("name") or "").split())
        if not full:
            return "", False, False
        phones = self._parts.setdefault("phone", {})
        if entity not in phones:
            twin = any(x != entity for x in self.plain().whole.get(_fold_name(full), ()))
            phones[entity] = (full, spoken_name(full) != full or twin, spoken_name(full, AR_LATIN_WORDS - 1) != full)
        return phones[entity]


_BARE_KINDS = ("script", "scene", "automation")


def _name_to_say(entity: str | None, full: str, kind: str, lang: str, bare: bool, own: bool, names: dict | None,
                 max_words: int = AR_LATIN_WORDS) -> tuple[str, str, list]:
    """(Arabic noun, the name to say, the other rows of that name). N8: the short form of a name is said only when it is
    neither equal to nor the beginning of any OTHER row's name, alias or short form (as those rows would be spoken here); else the
    whole name is said, whatever the length of the question. The list is not empty when even the whole name, as said,
    is another row's: the question then adds the room or the entity id (device_phrase)."""
    def said(e, name, is_own):
        return _dress(e, name, kind, lang, bare, is_own) if e else ("", name)

    rows = Spoken.of(names).dressed(kind, lang, bare)

    def free(sh):
        name = said(entity, sh, own)[1]
        return not any(_points_elsewhere(x, full if x == sh else name, rows.forms[max_words], (entity,)) for x in {sh, name})

    usual, sh = spoken_name(full), spoken_name(full, max_words)
    # a name whose usual short form is another row's is said whole, never cut shorter still
    if sh != full and (usual == full or free(usual)) and (sh == usual or free(sh)):
        return *said(entity, sh, own), []
    ar_word, name = said(entity, full, own)
    return ar_word, name, [e for e in rows.whole.get(_fold_name(name), ()) if e != entity] if entity else []


def _area_to_say(full: str, names: dict | None, max_words: int = AR_LATIN_WORDS) -> str:
    """N8 for an area: its short form is said only when it is no other area's name."""
    full = " ".join(str(full).split())
    sh = spoken_name(full, max_words)
    if sh == full:
        return full
    folded = Spoken.of(names).areas()[max_words]
    usual = spoken_name(full)
    return full if any(x != full and _points_elsewhere(x, full, folded, (_fold_name(full),)) for x in (usual, sh)) else sh


def _undo_of(kind: str) -> str:
    if kind in KIND_UNDO:
        return KIND_UNDO[kind]
    return "cannot" if kind == "camera" else "can"


def _more_devices(n: int, lang: str, gen: bool = False) -> str:
    if n <= 0:
        return ""
    if n == 1:
        return t("dev_1_gen" if gen else "dev_1", lang)     # fix round 4 (V05): after a preposition
    if n == 2:
        return t("dev_2", lang)
    return t("dev_few" if n <= 10 else "dev_many", lang, n=AR_NUMBER_WORDS[n] if (lang == "ar" and n <= 10) else n)


def _more(n: int, lang: str, place: str | None, gen: bool = False) -> str:
    """The other devices a call names ("and 2 more"), and, for a call that also selects devices by area id, floor,
    label or device id (fix round 4, H5), "and other devices it reaches"."""
    if place == "unseen":
        return t("dev_unseen", lang)       # round 7: "and other devices" also stands for the count
    return _more_devices(n, lang, gen)


def device_phrase(args: dict, kind: str, lang: str, names: dict | None, bare: bool = False,
                  entity: str | None = None, place: str | None = None, max_words: int = AR_LATIN_WORDS) -> str:
    """P07: the owner's name for the row when it is written in Arabic letters (Arabic) or any name (English), else
    the entity's words; in Arabic, Latin words in «» quotes (the phone keeps the whole name).
    Fix round (M02): a camera or an alarm keeps its kind's word in English; `bare` gives the English name without
    "the" (for "the <name> script"). Fix round 2: `entity` names the device to speak (the strictest of several).
    Round 7, fix rounds 1 and 2 (N8, N15): the name said is no other row's (_name_to_say); a device whose whole name
    is also another row's is told apart by its room when the room does so, else by its entity id, always."""
    if place == "any" and not entity:
        return t("device_unnamed", lang)           # fix round 3 (W03, W08)
    if place and place.startswith("area:") and not entity:
        return t("device_area", lang, name=_area_words(place[5:], lang, names, max_words))
    ents = [entity] if entity else _entities(args)
    if not ents:
        named = _named_entity(args, names)
        if named:
            ents = [named]
    twins: list[str] = []
    if not ents:
        name = next((args[k] for k in ("name", "device", "area", "room") if isinstance((args or {}).get(k), str)
                     and args[k].strip()), "")
        if not name:
            return t("device_unnamed", lang)
        ar_word, name, _ = _name_to_say(None, " ".join(name.split()), kind, lang, bare, True, names, max_words)
    else:
        e = ents[0]
        full = " ".join(str(((names or {}).get(e) or {}).get("name") or "").split())
        own = bool(full)
        if not own:
            full = _entity_words(e)
            if kind == "camera" and "camera" not in full.split():
                full += " camera"
        ar_word, name, twins = _name_to_say(e, full, kind, lang, bare, own, names, max_words)
    if lang == "ar":
        said = t("device_arabic_name" if _ARABIC.search(name) else "device", lang, name=name)
        said = (ar_word + " " if ar_word else "") + said
    else:
        said = name if bare else t("device", lang, name=name)
    if twins:
        if _room_tells_apart(ents[0], name, twins, names, lang):
            return t("device_in_room", lang, device=said,
                     area=_area_words(names[ents[0]]["area"], lang, names, AR_LATIN_WORDS))
        # M7-2R03: beside the id the name's short form will do, when it is no other name's
        sh = _dress(ents[0], _short_beside_id(ents[0], full, twins, names, max_words), kind, lang, bare, own)[1]
        said = t("device_told_apart", lang, device=said.replace(name, sh, 1), id=re.sub(r"[._]+", " ", ents[0]))
    return said


def _short_beside_id(entity: str, full: str, twins: list, names: dict | None, max_words: int) -> str:
    sh = spoken_name(full, max_words)
    if sh == full:
        return sh
    others = Spoken.of(names).plain().forms[max_words]
    return full if _points_elsewhere(sh, full, others, {entity, *twins}) else sh


def _area_words(area, lang: str, names: dict | None, max_words: int) -> str:
    """An area's name as it is said (N8), in «» when it is a Latin name in an Arabic question."""
    said = _area_to_say(area, names, max_words)
    return "«" + said + "»" if lang == "ar" and not _ARABIC.search(said) else said


def _room_tells_apart(entity: str, name: str, twins: list, names: dict | None, lang: str) -> bool:
    """Fix round 2 (N15): the room tells a device from the others of its name when its row records one, every other
    such row records another one, and "<name> in <room>", with the room whole and as it is spoken (M7-2R02: a long
    room name is said short), is itself no row's name or the beginning of one."""
    def room(e):
        row = (names or {}).get(e)
        area = row.get("area") if isinstance(row, dict) else None
        return _fold_name(area) if isinstance(area, str) else ""

    mine = room(entity)
    if not mine or any(room(x) in ("", mine) for x in twins):
        return False
    area = names[entity]["area"]
    said = [_fold_name(t("device_in_room", lang, device=name, area=a)) + " "
            for a in (area, _area_words(area, lang, names, AR_LATIN_WORDS))]
    starts = Spoken.of(names).plain().starts
    return not any(starts.owned(x, False, ()) for x in said)


def undo_clause(undo: str, lang: str, undo_days: int, has_recipients: bool) -> str:
    """The clause that says whether it can be undone; "" for "unsaid" (fix round 2, N14)."""
    if undo == "unsaid":
        return ""
    if undo == "invite":
        undo = "cannot" if has_recipients else "can"
    if undo == "days":
        return t("undo_days", lang, days=days_phrase(undo_days, lang))
    if undo == "remove_later":
        return t("undo_remove_later", lang)
    if undo == "none":
        return t("undo_none", lang)
    if undo == "may_open":
        return t("undo_may_open", lang)
    return t("undo_can" if undo == "can" else "undo_cannot", lang)


def _default_undo_days() -> int:
    try:
        from ..paths import load_data
        return int(load_data("app_defaults.json").get("forget_undo_days", 7))
    except Exception:  # noqa: BLE001 - the text never fails for want of a figure
        return 7


def answer_line(by: str, lang: str = "en", how: dict | None = None) -> str:
    """The last sentence: how to answer. English from `how` (session.HOW_TO_ANSWER, read live) when given."""
    by = by if by in ("phone", "crown_or_phone", "voice_ok") else "crown_or_phone"
    if lang != "ar" and how is not None:
        return how.get(by, how.get("crown_or_phone", ""))
    return t(f"answer_{by}", lang)


def first_sentence(req, lang: str = "en", names: dict | None = None, undo_days: int | None = None) -> str:
    """Sentence 1. Round 7, fix round 1: the warning form is kept within WARNING_WORDS by saying one word less of the
    name, then by leaving out the item. The device's name still follows N8 in every one of them, and the room or the id
    that tells two devices of one name apart is never left out (fix round 2, N15); when none is short enough, the
    first one is said: the right device comes before the length."""
    lang = "ar" if lang == "ar" else "en"
    first = _first_sentence(req, lang, names, undo_days)
    warning = t("undo_may_open", lang)
    if warning not in first:
        return first
    room = WARNING_WORDS - len(answer_line("phone", lang).split())
    shorter = ({}, {"max_words": AR_LATIN_WORDS - 1}, {"max_words": AR_LATIN_WORDS - 1, "with_item": False})
    strict = tuple(getattr(req, "strict", None) or ())
    if strict and first.endswith(warning + "."):
        # the house step, fix round 3 (HOUSE-R201): the known locks, doors, alarms and cameras take the place of the general
        # warning, in the fullest form that keeps the limit; never longer than the warning would have been when none does
        starts: list[str] = []
        clauses = strict_clauses(strict, lang, names)
        for clause in clauses:
            for n, kw in enumerate(shorter):
                if n == len(starts):
                    starts.append((_first_sentence(req, lang, names, undo_days, **kw) if kw else first)[:-len(warning) - 1])
                if len((starts[n] + clause).split()) <= room:
                    return starts[n] + clause + "."
        return starts[0] + next(c for c in clauses if len(c.split()) <= len(warning.split())) + "."
    for kw in shorter:
        s = _first_sentence(req, lang, names, undo_days, **kw)
        if len(s.split()) <= room:
            return s
    return first


# ---- the house step, fix round 3 (HOUSE-R201): the strict devices a call for many devices reaches (house_reach)

def _count_of(noun: str, n: int, lang: str) -> str:
    """"2 locks"; Arabic: the number and the noun agree (M7-108)."""
    words = AR_NUMBER_WORDS_F if noun in ("camera", "blind") else AR_NUMBER_WORDS
    if noun == "reach" and n > 1:
        noun = "device"                  # from two on the noun is the same after the preposition
    form = {1: "1", 2: "2"}.get(n, "few" if n <= 10 else "many")
    return t(f"n_{noun}_{form}", lang, n=words[n] if lang == "ar" and 3 <= n <= 10 else n)


def _effect(d, what: str, lang: str) -> str:
    return t(f"strict_{'' if d.sure else 'may_'}{d.effect}", lang, what=what)


def _strict_name(d, lang: str, names: dict | None) -> str:
    """The device as the question says it: its whole name, never a shortened one (N8), with its id when another row or
    another device of the house has that name; its id's words when it has no name."""
    kind = "unlock" if d.effect == "unlock" else ""
    full = d.name or _entity_words(d.entity)
    ar_word, name = _dress(d.entity, full, kind, lang, False, bool(d.name))
    said = t("device_arabic_name" if lang == "ar" and _ARABIC.search(name) else "device", lang, name=name)
    twins = [e for e in Spoken.of(names).dressed(kind, lang, False).whole.get(_fold_name(name), ()) if e != d.entity]
    if d.twin or twins:
        said = t("device_told_apart", lang, device=said, id=re.sub(r"[._]+", " ", d.entity))
    if f"strict_dev_{d.noun}" in TEXT and (d.noun != "camera" or house_rule.domain_of(d.entity) in house_rule.CAMERA_DOMAINS):
        return t(f"strict_dev_{d.noun}", lang, device=said)
    return ar_word + " " + said if ar_word else said


def strict_clauses(strict, lang: str, names: dict | None) -> list[str]:
    """What the call does to them, the fullest form first: the one device by name, or how many of each kind; then the
    gravest kind and how many more; then "and more"; then only how many."""
    groups: dict[tuple, list] = {}
    for d in strict:
        groups.setdefault((d.effect, d.sure, d.noun), []).append(d)
    counts = [_effect(g[0], _count_of(g[0].noun, len(g), lang), lang) for g in groups.values()]
    forms = [_effect(strict[0], _strict_name(strict[0], lang, names), lang)] if len(strict) == 1 else []
    forms.append(_listing(counts, "strict_and", lang))
    if len(counts) > 1:
        rest = len(strict) - len(next(iter(groups.values())))
        forms.append(_listing([counts[0], t("strict_reach", lang, what=_count_of("other", rest, lang))], "strict_and", lang))
        forms.append(t("strict_and_more", lang, what=counts[0]))
    forms.append(t("strict_reach", lang, what=_count_of("reach", len(strict), lang)))
    return [t("undo_strict", lang, what=f) for f in forms]


def _listing(parts: list[str], key: str, lang: str) -> str:
    return parts[0] if len(parts) == 1 else t(key, lang).join(parts[:-1]) + t(f"{key}_last", lang) + parts[-1]


def strict_lines(strict, lang: str) -> list[str]:
    """For the phone: each of them with what happens to it, its whole name and its id; over PHONE_DEVICES, how many more
    there are and of which kinds."""
    lines = []
    for d in strict[:PHONE_DEVICES]:
        name = d.name or _entity_words(d.entity)
        if lang == "ar" and not _ARABIC.search(name):
            name = "«" + name + "»"
        if f"strict_dev_{d.noun}" in TEXT and (d.noun != "camera" or house_rule.domain_of(d.entity) in house_rule.CAMERA_DOMAINS):
            name = t(f"strict_dev_{d.noun}", lang, device=name)
        lines.append(t("phone_strict", lang, what=_effect(d, name, lang), id=d.entity))
    rest = strict[PHONE_DEVICES:]
    if rest:
        kinds = [t(f"kind_{k}", lang) for k in house_reach.NOUNS if any(d.noun == k for d in rest)]
        lines.append(t("phone_strict_more", lang, n=len(rest), kinds=_listing(kinds, "kinds_or", lang)))
    return lines


def _first_sentence(req, lang: str, names: dict | None, undo_days: int | None, max_words: int = AR_LATIN_WORDS,
                    with_item: bool = True) -> str:
    lang = "ar" if lang == "ar" else "en"

    def device(kind, entity, place, bare=False):
        return device_phrase(args, kind, lang, names, bare=bare, entity=entity, place=place, max_words=max_words)
    args = dict(getattr(req, "tool_input", None) or {})
    server, short = tool_parts(req.tool_name)
    v = verb_of(short)
    kind, undo = v if v else ("unknown", "cannot")
    if not req.tool_name.startswith("mcp__"):
        kind, undo = "unknown", "cannot"
    house = req.tool_name.startswith("mcp__") and house_rule.is_house_call(req.tool_name, args, house_patterns())
    if kind in DEVICE_KINDS and not house:
        kind, undo = "unknown", "cannot"          # a device verb only for a house call
    entity, others, figure, place = None, 0, None, None
    if house:
        hk = house_call(short, args, names)       # fix round 2 (H3): house_rule's reading, as the policy decides
        if hk is not None:
            kind, undo, entity, others, figure, place = hk[:6]
            exception = hk[6] if len(hk) > 6 else None
            # fix round 5 (H6 (1)): a question whose decision is the phone is the named strict form, the warning form
            # or a stated exception; anything else gets the warning (a mild verb is never left alone)
            if getattr(req, "confirm_by", "") == "phone" and not phone_form(kind, undo, exception):
                undo = "may_open"
            # round 7, fix rounds 1 and 2 (N9, N14): "it can be undone" is never said about a call that names or
            # reaches a security kind, or whose target has no row; nor is "it can't be undone", which is untrue of a
            # locked door. No house command is known to be beyond taking back, so there the question says neither
            if undo == "cannot" or (undo == "can" and not exception and not _only_comfort_rows(short, args, names)):
                undo = "unsaid"
        elif getattr(req, "confirm_by", "") == "phone":
            # N9: a house call with nothing the brain can name, decided for the phone: the warning too
            undo = "may_open"
            if kind == "unknown":
                kind, place = "unsure", "any"
        if getattr(req, "target_unsure", False) and kind not in PHONE_FORM_EXCEPTIONS["provable_read"]:
            undo = "may_open"             # round 7 (N2): the name may be another device's on the house server
        if hk is not None and exception and getattr(req, "strict", None):
            undo = "may_open"             # fix round 3 (HOUSE-R201): no mild form for a room with such a device
    rec = recipients(args)
    item = item_text(args) if with_item else ""
    days = _default_undo_days() if undo_days is None else int(undo_days)
    # what will happen
    if kind == "list_devices":
        action = t("act_list_devices", lang)
        item = ""
    elif kind in ("unknown_device", "unsure", "comfort_call"):
        # round 7 (U3-02): "I'll run a house command on ..." in both languages; the tool's own words are on the phone
        dev = device(kind, entity, place) + _more(others, lang, place, gen=True)
        action = t("act_house_command", lang, device=dev)
        item = ""
    elif kind == "move":
        action = t("act_move", lang, device=device(kind, entity, place)
                   + _more(others, lang, place), n=f"{figure:g}")
        item = ""
    elif kind in DEVICE_KINDS:
        bare = kind in ("script", "scene", "automation")
        dev = device(kind, entity, place, bare)
        key = f"act_{kind}"
        if not entity and place and place != "unseen" and f"{key}_place" in TEXT:
            key += "_place"             # fix round 4 (V05): "سأوقف إنذار كل جهاز في ..."
        elif entity and f"{key}_many" in TEXT and (others or place == "unseen"):
            key += "_two" if others == 1 and place != "unseen" else "_many"       # M7-108: "أقفالها", not "قفله"
        if bare:                        # fix round 3 (W08): "the movie scene and 1 more", not "the movie and 1 more scene"
            action = t(key, lang, device=dev) + _more(others, lang, place)
        else:
            action = t(key, lang, device=dev + _more(others, lang, place))
        item = ""                       # a house call names its device; its other fields are on the phone
    elif kind in ("send", "share", "delete"):
        action = t(f"act_{kind}" if item else f"act_{kind}_bare", lang)
    elif kind == "unknown":
        action = t("act_unknown", lang)
        if lang != "ar":
            action += " " + (" ".join(_words_of(short)) or req.tool_name)
    else:
        action = t(f"act_{kind}", lang)
    # to whom
    who = ""
    if rec:
        prefix = "inv" if kind == "event" else "more"
        more = _count_phrase(len(rec) - 1, lang, prefix)
        key = {"event": "invite", "share": "to_share", "unknown": "to_unknown"}.get(kind, "to")
        who = t(key, lang, first=spoken_recipient(rec[0], lang), more=more)
    # through which account
    named = bool(server) and server.lower() not in OWN_SERVERS
    if house and undo == "may_open":
        via = ""                        # round 7 (decision 15): the warning form names no account (the phone does), so
        #                                 that it stays within 30 words for a device name of up to 24 characters
    elif kind in ("unknown_device", "unsure", "comfort_call"):
        via = t("via", lang, account=account_name(server, lang)) if named else ""
    elif kind == "unknown":
        via = t("via_unknown", lang, account=account_name(server, lang)) if named else ""
        if lang == "ar":                # fix round (M09): "سأنفّذ أداة من zoom لـ a، اسمها على الهاتف"
            via, who = via + who + t("unknown_tail", lang), ""
    elif named:
        via = t("via_cart" if kind == "cart" else "via", lang, account=account_name(server, lang))
    else:
        via = ""
    # the first words or the item
    words = first_words(item) if item else ""
    item_part = t("item", lang, words=words) if words else ""
    clause = undo_clause(undo, lang, days, bool(rec))
    return t("frame" if clause else "frame_no_undo", lang, action=action, who=who, via=via, item=item_part,
             undo=clause)


def confirm_question_text(req, lang: str = "en", names: dict | None = None, undo_days: int | None = None,
                          how: dict | None = None) -> str:
    """The spoken question for a policy 'ask': sentence 1 (what, to whom, through which account, the first words or
    the item, whether it can be undone), then how to answer. The policy's reason is not spoken (design 2.1 rule 8);
    it is on the phone and in the event."""
    by = getattr(req, "confirm_by", "crown_or_phone") or "crown_or_phone"
    lang = "ar" if lang == "ar" else "en"
    return f"{first_sentence(req, lang, names, undo_days)} {answer_line(by, lang, how)}"


def deep_question_text(lang: str = "en", how: dict | None = None) -> str:
    lang = "ar" if lang == "ar" else "en"
    return f"{t('deep', lang)} {answer_line('crown_or_phone', lang, how)}"


def spoken_yes_reminder(by: str, lang: str = "en", how: dict | None = None) -> str:
    """Said once when a spoken yes answers a question that needs the crown or the phone."""
    lang = "ar" if lang == "ar" else "en"
    return f"{t('spoken_yes_reminder', lang)} {answer_line(by, lang, how)}"


def confirm_phone_text(req, question: str, lang: str = "en", timeout_s: float | None = None,
                       names: dict | None = None) -> str:
    """What the paired phone shows (design 2.4): the spoken question, then the tool's full name and account, every
    recipient in full, the full text, the policy's reason and the answer window. Never written to disk here.
    Round 7 (decision 15): the owner's whole name of each device the call names whose spoken name was shortened."""
    lang = "ar" if lang == "ar" else "en"
    args = dict(getattr(req, "tool_input", None) or {})
    server, _short = tool_parts(req.tool_name)
    strict = tuple(getattr(req, "strict", None) or ())       # the house step, fix round 3 (HOUSE-R201): before all else
    lines = [question, *strict_lines(strict, lang), t("phone_tool", lang, tool=req.tool_name, account=server or "-")]
    rec = recipients(args)
    if rec:
        lines.append(t("phone_to", lang, who=", ".join(rec)))
    for txt in full_texts(args):
        lines.append(t("phone_text", lang, text=txt))
    # fix round (M02): every other argument of the call, by name and value (the domain, the service, the entity ...)
    shown = set(RECIPIENT_KEYS + EXTRA_RECIPIENT_KEYS) | {k for k in ITEM_KEYS
                                                           if isinstance(args.get(k), str) and args[k].strip()}
    for k, v in args.items():
        if k in shown or v is None or v == "" or v == [] or v == {}:
            continue
        lines.append(t("phone_arg", lang, field=str(k), value=_phone_value(v)))
    ents = _entities(args)
    if req.tool_name.startswith("mcp__") and house_rule.is_house_call(req.tool_name, args, house_patterns()):
        named = set(ents)
        ents += [e for e in house_rule.read_call(_short, args, names).devices if e not in named]   # named by name (N8)
    # shortened in speech, or (fix round 1, N8) another row's name too: the entity id tells which one it is
    spoken, whole, told = Spoken.of(names), [], {d.entity for d in strict}
    for e in ents:
        if e in told:                      # with what happens to it, above
            continue
        full, always, unless_said = spoken.phone(e)
        if always or (unless_said and full not in question):
            whole.append((e, full))
    room = max(PHONE_DEVICES - len(strict), 0)
    if len(whole) > room:               # HOUSE-R101: a fixed number of lines, whatever is no comfort device first
        whole.sort(key=lambda x: _row_comfort(x[0], names))
    lines += [t("phone_device", lang, entity=e, name=full) for e, full in whole[:room]]
    if len(whole) > room:
        lines.append(t("phone_devices_more", lang, n=len(whole) - room))
    if getattr(req, "reason", ""):
        lines.append(t("phone_reason", lang, reason=req.reason))
    if timeout_s:
        lines.append(t("phone_window", lang, secs=seconds_phrase(int(timeout_s), lang)))
    return "\n".join(lines)


def _phone_value(v) -> str:
    if isinstance(v, str):
        return v
    try:
        import json
        return json.dumps(v, ensure_ascii=False, sort_keys=True)
    except (TypeError, ValueError):
        return str(v)


def seconds_phrase(n: int, lang: str) -> str:
    """Fix round (M09): 1 ثانية واحدة, 2 ثانيتين, 3 to 10 ثوانٍ, 11 on ثانية."""
    if n == 1:
        return t("secs_1", lang)
    if n == 2:
        return t("secs_2", lang)
    return t("secs_few" if 3 <= n <= 10 else "secs_many", lang, n=n)


HOW_TO_ANSWER_EN = {k: TEXT[f"answer_{k}"][0] for k in ("phone", "crown_or_phone", "voice_ok")}
HOW_TO_ANSWER_AR = {k: TEXT[f"answer_{k}"][1] for k in ("phone", "crown_or_phone", "voice_ok")}
SPOKEN_YES_REMINDER = {"en": TEXT["spoken_yes_reminder"][0], "ar": TEXT["spoken_yes_reminder"][1]}
