import random
from telegram import Update
from telegram.ext import CommandHandler, CallbackContext
from src.models.models import SessionLocal, User, Game, Score, Warning, AdminLog
import json
from datetime import datetime, timedelta
import os

class SeotdaGame:
    def __init__(self):
        self.deck = self.create_deck()
        self.players = {}

    def create_deck(self):
        # 1-10 광과 피 생성
        gwang = [f"{i}광" for i in range(1, 11)]  # 1광~10광
        pi = [f"{i}피" for i in range(1, 11)]     # 1피~10피
        return gwang + pi

    def shuffle_deck(self):
        random.shuffle(self.deck)

    def deal_cards(self, num_players=2):
        self.shuffle_deck()
        hands = {}
        for i in range(num_players):
            hands[f"player_{i+1}"] = [self.deck.pop(), self.deck.pop()]
        return hands

    def calculate_score(self, hand):
        card1, card2 = hand
        # 점수 계산 로직 (간단 버전)
        scores = {
            "1광": 11, "2광": 12, "3광": 13, "4광": 14, "5광": 15, "6광": 16, "7광": 17, "8광": 18, "9광": 19, "10광": 20,
            "1피": 1, "2피": 2, "3피": 3, "4피": 4, "5피": 5, "6피": 6, "7피": 7, "8피": 8, "9피": 9, "10피": 10
        }
        score1 = scores.get(card1, 0)
        score2 = scores.get(card2, 0)
        
        # 땡 계산 (같은 숫자)
        if score1 // 10 == score2 // 10 and score1 % 10 == score2 % 10:
            return f"{score1 % 10}땡"
        # 광땡 (광 3,7,8)
        if "광" in card1 and "광" in card2:
            gwang_nums = {3,7,8}
            if score1 % 10 in gwang_nums and score2 % 10 in gwang_nums:
                return "광땡"
        # 피땡 (피 1,2,3)
        if "피" in card1 and "피" in card2:
            pi_nums = {1,2,3}
            if score1 % 10 in pi_nums and score2 % 10 in pi_nums:
                return "피땡"
        # 일반 점수
        total = (score1 + score2) % 10
        return f"{total}점"

    def determine_winner(self, hands):
        scores = {player: self.calculate_score(hand) for player, hand in hands.items()}
        # 간단 비교 (높은 점수 승)
        winner = max(scores, key=lambda p: self.score_value(scores[p]))
        return winner, scores

    def score_value(self, score_str):
        # 점수 문자열을 숫자로 변환
        if "땡" in score_str:
            if "광땡" in score_str:
                return 100
            elif "피땡" in score_str:
                return 90
            else:
                return 80 + int(score_str[0])
        else:
            return int(score_str[0])

class GameHandler:
    def __init__(self):
        self.game = SeotdaGame()

    def get_or_create_user(self, telegram_id, username=None, first_name=None):
        session = SessionLocal()
        try:
            user = session.query(User).filter(User.telegram_id == telegram_id).first()
            if not user:
                user = User(telegram_id=telegram_id, username=username, first_name=first_name)
                session.add(user)
                session.commit()
            return user
        finally:
            session.close()

    def start_game(self, update: Update, context: CallbackContext) -> None:
        user = self.get_or_create_user(update.effective_user.id, update.effective_user.username, update.effective_user.first_name)
        
        # Parse number of players from command arguments
        num_players = 2  # default
        if context.args and len(context.args) > 0:
            try:
                num_players = int(context.args[0])
                if num_players < 2 or num_players > 6:
                    num_players = 2
            except ValueError:
                num_players = 2
        
        hands = self.game.deal_cards(num_players)
        winner, scores = self.game.determine_winner(hands)
        
        # Save game to DB
        session = SessionLocal()
        try:
            game = Game(players=json.dumps(list(hands.keys())), winner_id=user.id if winner == "player_1" else None, scores=json.dumps(scores))
            session.add(game)
            session.commit()
            
            # Save scores
            for player, score in scores.items():
                score_obj = Score(user_id=user.id, game_id=game.id, score=self.game.score_value(score))
                session.add(score_obj)
            session.commit()
            
            # Update user stats
            if winner == "player_1":
                user.total_games += 1
                user.total_wins += 1
            else:
                user.total_games += 1
            session.commit()
        finally:
            session.close()
        
        message = f"Seotda 게임 시작! ({num_players}명 플레이어)\n"
        for player, hand in hands.items():
            message += f"{player}: {hand[0]}, {hand[1]} -> {scores[player]}\n"
        message += f"승자: {winner} 🎉"
        
        update.message.reply_text(message)

    def end_game(self, update: Update, context: CallbackContext) -> None:
        update.message.reply_text("게임이 종료되었습니다.")

    def show_stats(self, update: Update, context: CallbackContext) -> None:
        user = self.get_or_create_user(update.effective_user.id)
        message = f"당신의 통계:\n총 게임: {user.total_games}\n승리: {user.total_wins}\n승률: {user.total_wins / user.total_games * 100 if user.total_games > 0 else 0:.1f}%"
        update.message.reply_text(message)

    def show_ranking(self, update: Update, context: CallbackContext) -> None:
        session = SessionLocal()
        try:
            users = session.query(User).order_by(User.total_wins.desc()).limit(10).all()
            message = "랭킹:\n"
            for i, user in enumerate(users, 1):
                win_rate = user.total_wins / user.total_games * 100 if user.total_games > 0 else 0
                message += f"{i}. {user.first_name or user.username}: 승리 {user.total_wins}, 승률 {win_rate:.1f}%\n"
            update.message.reply_text(message)
        finally:
            session.close()

    def ban_user(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            update.message.reply_text("이 명령어는 그룹 채팅에서만 사용할 수 있습니다.")
            return
        
        # 봇의 관리자 권한 확인
        bot_member = update.effective_chat.get_member(context.bot.id)
        if not bot_member.can_restrict_members:
            update.message.reply_text("봇에게 사용자 제한 권한이 없습니다.")
            return
        
        # 사용자 권한 확인 (관리자만 사용 가능)
        user_member = update.effective_chat.get_member(update.effective_user.id)
        if not user_member.status in ['administrator', 'creator']:
            update.message.reply_text("관리자만 이 명령어를 사용할 수 있습니다.")
            return
        
        # 대상 사용자 ID 얻기
        if update.message.reply_to_message:
            target_user_id = update.message.reply_to_message.from_user.id
        elif context.args and context.args[0].isdigit():
            target_user_id = int(context.args[0])
        else:
            update.message.reply_text("사용법: 메시지에 답장하거나 /ban user_id를 입력하세요.")
            return
        
        try:
            context.bot.ban_chat_member(update.effective_chat.id, target_user_id)
            update.message.reply_text(f"사용자를 밴했습니다.")
            
            # 로그 전송
            self.log_to_channel(context, "ban", update.message.reply_to_message.from_user if update.message.reply_to_message else None, update.effective_user, update.effective_chat)
        except Exception as e:
            update.message.reply_text(f"밴 실패: {str(e)}")

    def temp_ban_user(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            update.message.reply_text("이 명령어는 그룹 채팅에서만 사용할 수 있습니다.")
            return
        
        # 봇의 관리자 권한 확인
        bot_member = update.effective_chat.get_member(context.bot.id)
        if not bot_member.can_restrict_members:
            update.message.reply_text("봇에게 사용자 제한 권한이 없습니다.")
            return
        
        # 사용자 권한 확인 (관리자만 사용 가능)
        user_member = update.effective_chat.get_member(update.effective_user.id)
        if not user_member.status in ['administrator', 'creator']:
            update.message.reply_text("관리자만 이 명령어를 사용할 수 있습니다.")
            return
        
        if not context.args or len(context.args) < 2:
            update.message.reply_text("사용법: /tempban user_id 시간(분) 또는 답장 후 /tempban 시간(분)")
            return
        
        # 대상 사용자 ID 얻기
        if update.message.reply_to_message:
            target_user_id = update.message.reply_to_message.from_user.id
            duration = int(context.args[0]) * 60
        else:
            target_user_id = int(context.args[0])
            duration = int(context.args[1]) * 60
        
        try:
            context.bot.ban_chat_member(update.effective_chat.id, target_user_id, until_date=update.message.date + timedelta(seconds=duration))
            update.message.reply_text(f"사용자를 {duration // 60}분 동안 임시 밴했습니다.")
            
            # 로그 기록
            session = SessionLocal()
            try:
                admin_log = AdminLog(action="temp_ban", target_user_id=target_user_id, admin_user_id=update.effective_user.id, reason=f"임시 밴 {duration // 60}분", chat_id=update.effective_chat.id)
                session.add(admin_log)
                session.commit()
            finally:
                session.close()
        except Exception as e:
            update.message.reply_text(f"임시 밴 실패: {str(e)}")

    def mute_user(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            update.message.reply_text("이 명령어는 그룹 채팅에서만 사용할 수 있습니다.")
            return
        
        # 봇의 관리자 권한 확인
        bot_member = update.effective_chat.get_member(context.bot.id)
        if not bot_member.can_restrict_members:
            update.message.reply_text("봇에게 사용자 제한 권한이 없습니다.")
            return
        
        # 사용자 권한 확인
        user_member = update.effective_chat.get_member(update.effective_user.id)
        if not user_member.status in ['administrator', 'creator']:
            update.message.reply_text("관리자만 이 명령어를 사용할 수 있습니다.")
            return
        
        # 대상 사용자 ID 얻기
        if update.message.reply_to_message:
            target_user_id = update.message.reply_to_message.from_user.id
        elif context.args and len(context.args) >= 2 and context.args[0].isdigit():
            target_user_id = int(context.args[0])
            duration = int(context.args[1]) * 60
        else:
            update.message.reply_text("사용법: 메시지에 답장하거나 /mute user_id 시간(분)을 입력하세요.")
            return
        
        if 'duration' not in locals():
            duration = 60 * 60  # 기본 1시간
        
        try:
            from telegram import ChatPermissions
            permissions = ChatPermissions(can_send_messages=False)
            context.bot.restrict_chat_member(update.effective_chat.id, target_user_id, permissions, until_date=update.message.date + timedelta(seconds=duration))
            update.message.reply_text(f"사용자를 {duration // 60}분 동안 뮤트했습니다.")
        except Exception as e:
            update.message.reply_text(f"뮤트 실패: {str(e)}")

    def unmute_user(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            update.message.reply_text("이 명령어는 그룹 채팅에서만 사용할 수 있습니다.")
            return
        
        bot_member = update.effective_chat.get_member(context.bot.id)
        if not bot_member.can_restrict_members:
            update.message.reply_text("봇에게 사용자 제한 권한이 없습니다.")
            return
        
        user_member = update.effective_chat.get_member(update.effective_user.id)
        if not user_member.status in ['administrator', 'creator']:
            update.message.reply_text("관리자만 이 명령어를 사용할 수 있습니다.")
            return
        
        # 대상 사용자 ID 얻기
        if update.message.reply_to_message:
            target_user_id = update.message.reply_to_message.from_user.id
        elif context.args and context.args[0].isdigit():
            target_user_id = int(context.args[0])
        else:
            update.message.reply_text("사용법: 메시지에 답장하거나 /unmute user_id를 입력하세요.")
            return
        
        try:
            from telegram import ChatPermissions
            permissions = ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True)
            context.bot.restrict_chat_member(update.effective_chat.id, target_user_id, permissions)
            update.message.reply_text(f"사용자의 뮤트를 해제했습니다.")
        except Exception as e:
            update.message.reply_text(f"언뮤트 실패: {str(e)}")

    def warn_user(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            update.message.reply_text("이 명령어는 그룹 채팅에서만 사용할 수 있습니다.")
            return
        
        user_member = update.effective_chat.get_member(update.effective_user.id)
        if not user_member.status in ['administrator', 'creator']:
            update.message.reply_text("관리자만 이 명령어를 사용할 수 있습니다.")
            return
        
        # 대상 사용자 ID 얻기
        if update.message.reply_to_message:
            target_user_id = update.message.reply_to_message.from_user.id
            target_user = update.message.reply_to_message.from_user
        else:
            update.message.reply_text("사용법: 경고할 메시지에 답장해서 /warn [이유]를 입력하세요.")
            return
        
        reason = ' '.join(context.args) if context.args else "이유 없음"
        
        # 사용자 생성 또는 가져오기
        target_user_db = self.get_or_create_user(target_user_id, target_user.username, target_user.first_name)
        
        # 경고 추가
        session = SessionLocal()
        try:
            warning = Warning(user_id=target_user_db.id, warned_by=self.get_or_create_user(update.effective_user.id).id, reason=reason)
            session.add(warning)
            target_user_db.warnings += 1
            session.commit()
            
            # 로그 기록
            admin_log = AdminLog(action="warn", target_user_id=target_user_id, admin_user_id=update.effective_user.id, reason=reason, chat_id=update.effective_chat.id)
            session.add(admin_log)
            session.commit()
            
            update.message.reply_text(f"사용자 {target_user.first_name}에게 경고를 부여했습니다. (총 경고: {target_user_db.warnings}/3)")
            
            # 3번 경고 시 자동 ban
            if target_user_db.warnings >= 3:
                context.bot.ban_chat_member(update.effective_chat.id, target_user_id)
                update.message.reply_text(f"사용자 {target_user.first_name}가 3번 경고로 자동 밴되었습니다.")
                target_user_db.warnings = 0  # 리셋
                session.commit()
        except Exception as e:
            session.rollback()
            update.message.reply_text(f"경고 실패: {str(e)}")
        finally:
            session.close()

    def auto_mute(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            return
        
        message_text = update.message.text or ""
        bad_words = ["꺼져", "병신", "시발", "좆", "새끼", "fuck", "shit", "damn"]  # 실제 욕설로 커스터마이즈
        
        if any(word in message_text.lower() for word in bad_words):
            try:
                # 욕설 메시지 삭제
                context.bot.delete_message(chat_id=update.effective_chat.id, message_id=update.message.message_id)
                
                # 로그 기록
                session = SessionLocal()
                try:
                    admin_log = AdminLog(action="auto_delete", target_user_id=update.effective_user.id, admin_user_id=context.bot.id, reason="욕설 감지 - 메시지 삭제", chat_id=update.effective_chat.id)
                    session.add(admin_log)
                    session.commit()
                finally:
                    session.close()
                
                # 사용자에게 경고 메시지 전송 (삭제 후)
                warning_msg = context.bot.send_message(chat_id=update.effective_chat.id, text=f"@{update.effective_user.username or update.effective_user.first_name} 욕설은 사용하지 말아주세요!")
                
                # 경고 메시지도 10초 후 삭제
                import time
                time.sleep(10)
                try:
                    context.bot.delete_message(chat_id=update.effective_chat.id, message_id=warning_msg.message_id)
                except:
                    pass  # 경고 메시지 삭제 실패 시 무시
                
            except Exception as e:
                print(f"Auto delete failed: {e}")

    def user_stats(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            update.message.reply_text("이 명령어는 그룹 채팅에서만 사용할 수 있습니다.")
            return
        
        # 대상 사용자 ID 얻기
        if update.message.reply_to_message:
            target_user_id = update.message.reply_to_message.from_user.id
            target_user = update.message.reply_to_message.from_user
        elif context.args and context.args[0].startswith('@'):
            username = context.args[0][1:]
            # 유저네임으로 찾기 (간단하게)
            update.message.reply_text("유저네임으로 검색은 아직 지원되지 않습니다. 메시지에 답장하세요.")
            return
        else:
            update.message.reply_text("사용법: 메시지에 답장하거나 /userstats @username")
            return
        
        session = SessionLocal()
        try:
            user = session.query(User).filter(User.telegram_id == target_user_id).first()
            if not user:
                update.message.reply_text("사용자를 찾을 수 없습니다.")
                return
            
            # 경고 수
            warnings_count = session.query(Warning).filter(Warning.user_id == user.id).count()
            
            # 로그 수 (ban/mute)
            logs_count = session.query(AdminLog).filter(AdminLog.target_user_id == target_user_id).count()
            
            message = f"사용자: {target_user.first_name or 'Unknown'}\n"
            message += f"경고 수: {warnings_count}\n"
            message += f"관리 조치 수: {logs_count}\n"
            message += f"총 게임: {user.total_games}\n"
            message += f"승리: {user.total_wins}"
            
            update.message.reply_text(message)
        finally:
            session.close()

    def log_to_channel(self, context, action, target_user, admin_user, chat, reason=None):
        log_channel_id = os.getenv("LOG_CHANNEL_ID")
        if not log_channel_id:
            return
        
        message = f"관리 조치: {action}\n"
        message += f"대상: {target_user.first_name} (@{target_user.username})\n"
        message += f"관리자: {admin_user.first_name} (@{admin_user.username})\n"
        message += f"그룹: {chat.title}\n"
        if reason:
            message += f"이유: {reason}\n"
        message += f"시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        try:
            context.bot.send_message(chat_id=log_channel_id, text=message)
        except Exception as e:
            print(f"Log send failed: {e}")

    def welcome_message(self, update: Update, context: CallbackContext) -> None:
        for member in update.message.new_chat_members:
            message = f"환영합니다, {member.first_name}! 그룹 규칙을 지켜주세요. 😊"
            update.message.reply_text(message)

    def goodbye_message(self, update: Update, context: CallbackContext) -> None:
        member = update.message.left_chat_member
        message = f"{member.first_name}님이 그룹을 떠났습니다. 안녕히 가세요!"
        update.message.reply_text(message)

    def create_poll(self, update: Update, context: CallbackContext) -> None:
        if not update.effective_chat or update.effective_chat.type not in ['group', 'supergroup']:
            update.message.reply_text("이 명령어는 그룹 채팅에서만 사용할 수 있습니다.")
            return
        
        if not context.args or len(context.args) < 3:
            update.message.reply_text("사용법: /poll 질문 옵션1 옵션2 [옵션3...]")
            return
        
        question = context.args[0]
        options = context.args[1:]
        
        if len(options) < 2 or len(options) > 10:
            update.message.reply_text("옵션은 2개 이상 10개 이하로 입력하세요.")
            return
        
        try:
            poll = context.bot.send_poll(
                chat_id=update.effective_chat.id,
                question=question,
                options=options,
                is_anonymous=False
            )
            update.message.reply_text("투표가 생성되었습니다!")
        except Exception as e:
            update.message.reply_text(f"투표 생성 실패: {str(e)}")

    def abong_command(self, update: Update, context: CallbackContext) -> None:
        """아봉 명령어 - 재미있는 응답"""
        responses = [
            "아봉! 🐷",
            "왜 불러! 아봉이야! 😊",
            "아봉아봉! 무엇을 도와드릴까?",
            "아봉이 여기 있어요! 🎉",
            "아봉! 사랑해요 💕"
        ]
        response = random.choice(responses)
        update.message.reply_text(response)

    def reply_command(self, update: Update, context: CallbackContext) -> None:
        """리플 명령어 - 답장 기능"""
        if not context.args:
            update.message.reply_text("사용법: /리플 [메시지]\n답장할 메시지를 입력하세요.")
            return
        
        if not update.message.reply_to_message:
            update.message.reply_text("답장할 메시지에 답장(reply)해서 사용해주세요!")
            return
        
        message_text = " ".join(context.args)
        reply_to_user = update.message.reply_to_message.from_user
        
        # 답장 메시지 생성
        reply_text = f"@{reply_to_user.username or reply_to_user.first_name}\n{message_text}"
        
        update.message.reply_text(reply_text, reply_to_message_id=update.message.reply_to_message.message_id)

    def cute_command(self, update: Update, context: CallbackContext) -> None:
        """귀여운 응답 명령어"""
        responses = [
            "헤헤 귀여워! 😊",
            "나도 귀여워? 🥺",
            "귀여운 건 내가 제일 잘해! 💕",
            "귀여워서 미치겠어! 😍",
            "귀여움 폭발! 💥✨"
        ]
        response = random.choice(responses)
        update.message.reply_text(response)

    def angry_command(self, update: Update, context: CallbackContext) -> None:
        """화난 척 응답 명령어"""
        responses = [
            "화났다! 😠",
            "왜 그래! 🙄",
            "짜증 나! 😤",
            "화가 나서 못 참아! 💢",
            "아휴 짜증! 😒"
        ]
        response = random.choice(responses)
        update.message.reply_text(response)

    def love_command(self, update: Update, context: CallbackContext) -> None:
        """사랑 고백 응답 명령어"""
        responses = [
            "사랑해! 💕",
            "너무 사랑스러워! 😘",
            "사랑의 힘으로! 💖",
            "사랑해 사랑해! ❤️",
            "사랑이 넘쳐! 💓"
        ]
        response = random.choice(responses)
        update.message.reply_text(response)

    def dance_command(self, update: Update, context: CallbackContext) -> None:
        """춤 응답 명령어"""
        responses = [
            "춤춰 춤춰! 💃🕺",
            "신나는 춤! 🎶",
            "춤추자! 🕺💃",
            "파티 타임! 🎉",
            "춤 춰요! 🎵"
        ]
        response = random.choice(responses)
        update.message.reply_text(response)

    def food_command(self, update: Update, context: CallbackContext) -> None:
        """음식 추천 명령어"""
        foods = [
            "피자 먹고 싶어! 🍕",
            "치킨이 최고! 🍗",
            "떡볶이 땡겨! 🌶️",
            "아이스크림! 🍨",
            "케이크 먹자! 🎂"
        ]
        response = random.choice(foods)
        update.message.reply_text(response)
