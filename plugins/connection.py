
# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio
import logging

from info import ADMINS
from pyrogram import filters, Client, enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database.connections_mdb import (
    add_connection,
    all_connections,
    if_active,
    delete_connection
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)


@Client.on_message(
    (filters.private | filters.group) & filters.command("connect")
)
async def addconnection(client, message):

    userid = message.from_user.id if message.from_user else None

    if not userid:
        return await message.reply(
            f"You are anonymous admin. Use /connect {message.chat.id} in PM"
        )

    chat_type = message.chat.type

    # PRIVATE CHAT
    if chat_type == enums.ChatType.PRIVATE:

        if not message.command or len(message.command) < 2:
            return await message.reply_text(
                "<b>Enter in correct format!</b>\n\n"
                "<code>/connect groupid</code>\n\n"
                "<i>Get your Group ID by adding this bot to your group "
                "and using <code>/id</code></i>"
            )

        group_id = message.command[1]

    # GROUP CHAT
    elif chat_type in [
        enums.ChatType.GROUP,
        enums.ChatType.SUPERGROUP
    ]:
        group_id = message.chat.id

    else:
        return

    # VALIDATE GROUP AND USER PERMISSIONS
    try:
        group_id = str(group_id).strip()

        if group_id.lstrip("-").isdigit():
            group_id = int(group_id)

        group = await client.get_chat(group_id)
        group_id = group.id

        st = await client.get_chat_member(group_id, userid)

        if (
            st.status not in [
                enums.ChatMemberStatus.ADMINISTRATOR,
                enums.ChatMemberStatus.OWNER
            ]
            and userid not in ADMINS
        ):
            return await message.reply_text(
                "You should be an admin in Given group!"
            )

    except Exception as e:
        logger.exception("Group validation failed: %s", e)

        await message.reply_text(
            "Invalid Group ID!\n\n"
            "If correct, make sure I'm present in your group!"
        )
        return

    # CHECK BOT ADMIN PERMISSION
    try:
        bot_status = await client.get_chat_member(group_id, "me")

        if bot_status.status != enums.ChatMemberStatus.ADMINISTRATOR:
            return await message.reply_text(
                "Add me as an admin in group."
            )

        title = group.title

        # SAVE CONNECTION
        addcon = await add_connection(
            str(group_id),
            str(userid)
        )

        if addcon:

            await message.reply_text(
                f"Successfully connected to **{title}**\n"
                "Now manage your group from my PM!",
                parse_mode=enums.ParseMode.MARKDOWN
            )

            # NOTIFY ADMIN WHEN CONNECTED FROM GROUP
            if chat_type in [
                enums.ChatType.GROUP,
                enums.ChatType.SUPERGROUP
            ]:
                try:
                    await client.send_message(
                        userid,
                        f"Connected to **{title}**!",
                        parse_mode=enums.ParseMode.MARKDOWN
                    )
                except Exception:
                    pass

        else:
            await message.reply_text(
                "You're already connected to this chat!"
            )

    except Exception as e:
        logger.exception("Connection creation failed: %s", e)

        await message.reply_text(
            "Some error occurred! Try again later."
        )
        return


# DISCONNECT COMMAND

@Client.on_message(
    (filters.private | filters.group) & filters.command("disconnect")
)
async def deleteconnection(client, message):

    userid = message.from_user.id if message.from_user else None

    if not userid:
        return await message.reply(
            f"You are anonymous admin. Use /connect {message.chat.id} in PM"
        )

    chat_type = message.chat.type

    if chat_type == enums.ChatType.PRIVATE:

        return await message.reply_text(
            "Run /connections to view or disconnect from groups!"
        )

    elif chat_type in [
        enums.ChatType.GROUP,
        enums.ChatType.SUPERGROUP
    ]:

        group_id = message.chat.id

        try:
            st = await client.get_chat_member(group_id, userid)

            if (
                st.status not in [
                    enums.ChatMemberStatus.ADMINISTRATOR,
                    enums.ChatMemberStatus.OWNER
                ]
                and userid not in ADMINS
            ):
                return

            delcon = await delete_connection(
                str(userid),
                str(group_id)
            )

            if delcon:
                await message.reply_text(
                    "Successfully disconnected from this chat"
                )
            else:
                await message.reply_text(
                    "This chat isn't connected to me!\n"
                    "Do /connect to connect."
                )

        except Exception as e:
            logger.exception("Disconnect failed: %s", e)

            await message.reply_text(
                "Some error occurred! Try again later."
            )


# CONNECTION INLINE BUTTONS

async def connection_buttons(client, userid, groupids):

    async def one(groupid):

        try:
            chat, active = await asyncio.gather(
                client.get_chat(int(groupid)),
                if_active(str(userid), str(groupid))
            )

        except Exception:
            return None

        act = " - ACTIVE" if active else ""

        return [
            InlineKeyboardButton(
                text=f"{chat.title}{act}",
                callback_data=f"groupcb:{groupid}:{act}"
            )
        ]

    results = await asyncio.gather(
        *map(one, groupids)
    )

    return [row for row in results if row]


# CONNECTIONS COMMAND

@Client.on_message(
    filters.private & filters.command(["connections"])
)
async def connections(client, message):

    userid = message.from_user.id

    groupids = await all_connections(str(userid))

    if not groupids:
        return await message.reply_text(
            "There are no active connections!! "
            "Connect to some groups first."
        )

    buttons = await connection_buttons(
        client,
        userid,
        groupids
    )

    if buttons:

        await message.reply_text(
            "Your connected group details:\n\n",
            reply_markup=InlineKeyboardMarkup(buttons)
        )

    else:

        await message.reply_text(
            "There are no active connections!! "
            "Connect to some groups first."
        )
