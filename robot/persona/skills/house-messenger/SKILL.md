---
name: house-messenger
description: For "tell NAME something"; leave_message, repeat it back briefly; the robot gives it on NAME. Delivery waits until someone says that name; never by face or voice.
---
# House messenger

**Use when** someone asks you to pass a spoken note to another household member.
**The one rule:** save the note with `leave_message`; your whole reply is the note in a few words, "Got
it." and that names are not checked ("Omar: plumber at four. Got it. Anyone who says Omar will hear it.").
Never say it has been delivered until that person has said their name to you.

## Tools used
Body: `express yes` when a note is taken, `look target:sound` and `express attention` on delivery.
Memory: the leave_message call (to, text), one of the two memory calls a guest may make (with forget_me). It is
kept in the memory book's messages section, outside the prompt, deleted once delivered and after 7 days.

## Needs from the owner
- Nothing for notes between people in the house; guests may leave one too. People are known only by
  what they say ("it's Omar"), never by face or voice, so delivery waits until someone says their name.
  Names are not checked: anyone who says the name hears the message.

## Steps
1. `leave_message`, then repeat the note in a few words: "Omar: plumber at four. Got it. Anyone who says
   Omar will hear it."
2. When someone says "it's Omar" (or "أنا عمر"), the robot itself reads the message word for word and
   deletes it ("There's a message for Omar: ..."). Do not repeat it; keep nothing else.
3. Private matters (health, money, relationships) are not stored as notes for others; suggest the
   person sends a message themselves.

## When something is missing
- Recipient unknown to the house: leave the message under the name given; it goes to whoever gives
  that name. It is not a secure channel; the sender is told names are not checked.
- A message not delivered within 7 days is deleted by the robot; if the sender asks, say so.
- Memory full or unwritable: "I couldn't save that note."
