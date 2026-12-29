"""Weekly 60-Second Scam Drills gamified quiz router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user, get_optional_user
from app.database import get_db
from app.models.engagement import ScamDrillAttempt, ScamDrillQuestion, UserTimelineEvent
from app.models.user import User
from app.schemas.platform import (
    DrillAnswerRequest,
    DrillAnswerResponse,
    DrillListResponse,
    DrillQuestionOut,
)

router = APIRouter(prefix="/drills", tags=["Weekly Scam Drills"])


@router.get("", response_model=DrillListResponse, summary="List interactive Indian scam drill scenarios")
async def list_drills(
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    questions = (await db.execute(select(ScamDrillQuestion))).scalars().all()
    solved_ids: set[str] = set()
    if user is not None:
        attempts = (
            await db.execute(
                select(ScamDrillAttempt.question_id).where(
                    ScamDrillAttempt.user_id == user.id, ScamDrillAttempt.is_correct.is_(True)
                )
            )
        ).scalars().all()
        solved_ids = set(attempts)

    out_q = [
        DrillQuestionOut(
            id=q.id,
            category=q.category,
            scenario_title=q.scenario_title,
            prompt_text=q.prompt_text,
            channel_preview=q.channel_preview,
            options=q.options_json,
            xp_reward=q.xp_reward,
            difficulty=q.difficulty,
            already_answered_correctly=q.id in solved_ids,
        )
        for q in questions
    ]
    return DrillListResponse(
        questions=out_q,
        xp_points=user.xp_points if user else 0,
        streak_days=user.streak_days if user else 0,
        completed_count=len(solved_ids),
    )


@router.post(
    "/{question_id}/answer",
    response_model=DrillAnswerResponse,
    summary="Grade a scam drill response and award XP/streak",
)
async def answer_drill(
    question_id: str,
    payload: DrillAnswerRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    question = (
        await db.execute(select(ScamDrillQuestion).where(ScamDrillQuestion.id == question_id))
    ).scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Drill question not found.")

    is_correct = payload.selected_index == question.correct_index

    already_solved = (
        await db.execute(
            select(ScamDrillAttempt).where(
                ScamDrillAttempt.user_id == user.id,
                ScamDrillAttempt.question_id == question.id,
                ScamDrillAttempt.is_correct.is_(True),
            )
        )
    ).scalar_one_or_none()

    xp_earned = 0
    if is_correct and already_solved is None:
        xp_earned = question.xp_reward
        user.xp_points += xp_earned
        user.streak_days = max(1, user.streak_days + 1)
        db.add(
            UserTimelineEvent(
                user_id=user.id,
                event_type="drill_completed",
                title=f"Passed Scam Drill: {question.scenario_title} (+{xp_earned} XP)",
                description=f"Streak updated to {user.streak_days} days.",
                severity="safe",
            )
        )

    db.add(
        ScamDrillAttempt(
            user_id=user.id,
            question_id=question.id,
            selected_index=payload.selected_index,
            is_correct=is_correct,
            xp_earned=xp_earned,
        )
    )
    await db.commit()
    await db.refresh(user)

    return DrillAnswerResponse(
        is_correct=is_correct,
        correct_index=question.correct_index,
        explanation=question.explanation,
        xp_earned=xp_earned,
        total_xp=user.xp_points,
        streak_days=user.streak_days,
    )
