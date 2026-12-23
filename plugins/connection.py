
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


# --------------------------------------------------
# COMMON HELPERS
# --------------------------------------------------

def is_admin_user(userid):
    """Check whether a user belongs to the bot's admin list."""
    if userid is None:
        return False

    return userid in ADMINS or str(userid) in {
        str(admin) for admin in ADMINS
    }


async def safe_reply(client, message, text, **kwargs):
    """
    Send a reply without using the unsupported quote argument.
    """
    return await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_to_message_id=message.id,
        **kwargs
    )


# --------------------------------------------------
# CONNECT COMMAND
# --------------------------------------------------

@Client.on_message(
    (filters.private | filters.group) & filters.command("connect")
)
async def addconnection(client, message):

    userid = message.from_user.id if message.from_user else None

    if not userid:
        return await safe_reply(
            client,
            message,
            f"You are anonymous admin. Use /connect {message.chat.id} in PM"
        )

    chat_type = message.chat.type

    # PRIVATE CHAT
    if chat_type == enums.ChatType.PRIVATE:

        if not message.command or len(message.command) < 2:
            return await safe_reply(
                client,
                message,
                "<b>Enter in correct format!</b>\n\n"
                "<code>/connect groupid</code>\n\n"
                "<i>Get your Group ID by adding this bot to your group "
                "and using <code>/id</code></i>",
                parse_mode=enums.ParseMode.HTML
            )

        group_id = message.command[1]

    # GROUP CHAT
    elif chat_type in (
        enums.ChatType.GROUP,
        enums.ChatType.SUPERGROUP
    ):
        group_id = message.chat.id

    else:
        return

    # VALIDATE GROUP ID
    try:
        group_id = str(group_id).strip()

        if not group_id:
            return await safe_reply(
                client,
                message,
                "Please provide a valid Group ID!"
            )

        if group_id.lstrip("-").isdigit():
            group_id = int(group_id)

        group = await client.get_chat(group_id)
        group_id = group.id

    except Exception as e:
        logger.error("Group lookup failed: %s", e)

        return await safe_reply(
            client,
            message,
            "Unable to access this group!\n\n"
            "Check the Group ID and make sure I am present in the group."
        )

    # CHECK USER PERMISSIONS
    if not is_admin_user(userid):

        try:
            st = await client.get_chat_member(
                group_id,
                userid
            )

            if st.status not in (
                enums.ChatMemberStatus.ADMINISTRATOR,
                enums.ChatMemberStatus.OWNER
            ):
                return await safe_reply(
                    client,
                    message,
                    "You should be an admin in the given group!"
                )

        except Exception as e:
            logger.error("User permission check failed: %s", e)

            return await safe_reply(
                client,
                message,
                "Unable to verify your group permissions!\n"
                "Make sure you are a member and administrator."
            )

    # CHECK BOT ADMIN PERMISSION
    try:
        bot_status = await client.get_chat_member(
            group_id,
            "me"
        )

        if bot_status.status not in (
            enums.ChatMemberStatus.ADMINISTRATOR,
            enums.ChatMemberStatus.OWNER
        ):
            return await safe_reply(
                client,
                message,
                "Please add me as an administrator in the group."
            )

    except Exception as e:
        logger.error("Bot permission check failed: %s", e)

        return await safe_reply(
            client,
            message,
            "I cannot verify my permissions in this group!\n"
            "Make sure I am present and have administrator access."
        )

    # SAVE CONNECTION
    try:
        title = group.title or "Unnamed Group"

        addcon = await add_connection(
            str(group_id),
            str(userid)
        )

        if addcon:

            await safe_reply(
                client,
                message,
                f"<b>Successfully connected to {title}</b>\n\n"
                "Now manage your group from my PM!",
                parse_mode=enums.ParseMode.HTML
            )

            # NOTIFY USER IN PRIVATE CHAT
            if chat_type in (
                enums.ChatType.GROUP,
                enums.ChatType.SUPERGROUP
            ):
                try:
                    await client.send_message(
                        userid,
                        f"Successfully connected to <b>{title}</b>!",
                        parse_mode=enums.ParseMode.HTML
                    )

                except Exception as e:
                    logger.warning(
                        "Could not send connection notification: %s",
                        e
                    )

        else:
            await safe_reply(
                client,
                message,
                "You're already connected to this chat!"
            )

    except Exception as e:
        logger.exception("Connection creation failed: %s", e)

        await safe_reply(
            client,
            message,
            "Some error occurred while connecting!\n"
            "Please try again later."
        )


# --------------------------------------------------
# DISCONNECT COMMAND
# --------------------------------------------------

@Client.on_message(
    (filters.private | filters.group) & filters.command("disconnect")
)
async def deleteconnection(client, message):

    userid = message.from_user.id if message.from_user else None

    if not userid:
        return await safe_reply(
            client,
            message,
            "Please use /disconnect from your personal account."
        )

    chat_type = message.chat.type

    # PRIVATE CHAT
    if chat_type == enums.ChatType.PRIVATE:

        return await safe_reply(
            client,
            message,
            "Run /connections to view or disconnect from groups!"
        )

    # GROUP CHAT
    elif chat_type in (
        enums.ChatType.GROUP,
        enums.ChatType.SUPERGROUP
    ):

        group_id = message.chat.id

        try:

            # CHECK USER PERMISSIONS
            if not is_admin_user(userid):

                st = await client.get_chat_member(
                    group_id,
                    userid
                )

                if st.status not in (
                    enums.ChatMemberStatus.ADMINISTRATOR,
                    enums.ChatMemberStatus.OWNER
                ):
                    return

            # DELETE CONNECTION
            delcon = await delete_connection(
                str(userid),
                str(group_id)
            )

            if delcon:

                await safe_reply(
                    client,
                    message,
                    "Successfully disconnected from this chat."
                )

            else:

                await safe_reply(
                    client,
                    message,
                    "This chat isn't connected to me!\n"
                    "Do /connect to connect."
                )

        except Exception as e:
            logger.exception("Disconnect failed: %s", e)

            await safe_reply(
                client,
                message,
                "Some error occurred while disconnecting!\n"
                "Please try again later."
            )


# --------------------------------------------------
# CONNECTION INLINE BUTTONS
# --------------------------------------------------

async def connection_buttons(client, userid, groupids):

    async def one(groupid):

        try:

            chat, active = await asyncio.gather(
                client.get_chat(int(groupid)),
                if_active(
                    str(userid),
                    str(groupid)
                )
            )

            act = " - ACTIVE" if active else ""

            return [
                InlineKeyboardButton(
                    text=f"{chat.title}{act}",
                    callback_data=f"groupcb:{groupid}:{act}"
                )
            ]

        except Exception as e:
            logger.warning(
                "Could not load connected group %s: %s",
                groupid,
                e
            )
            return None

    results = await asyncio.gather(
        *(one(groupid) for groupid in groupids)
    )

    return [
        row for row in results
        if row is not None
    ]


# --------------------------------------------------
# CONNECTIONS COMMAND
# --------------------------------------------------

@Client.on_message(
    filters.private & filters.command("connections")
)
async def connections(client, message):

    userid = message.from_user.id if message.from_user else None

    if not userid:
        return await safe_reply(
            client,
            message,
            "Unable to identify your account."
        )

    try:

        groupids = await all_connections(str(userid))

        if not groupids:
            return await safe_reply(
                client,
                message,
                "There are no active connections!! "
                "Connect to some groups first."
            )

        buttons = await connection_buttons(
            client,
            userid,
            groupids
        )

        if buttons:

            await safe_reply(
                client,
                message,
                "Your connected group details:",
                reply_markup=InlineKeyboardMarkup(buttons)
            )

        else:

            await safe_reply(
                client,
                message,
                "There are no accessible connected groups."
            )

    except Exception as e:
        logger.exception("Connections command failed: %s", e)

        await safe_reply(
            client,
            message,
            "Unable to retrieve your connections!\n"
            "Please try again later."
        )
