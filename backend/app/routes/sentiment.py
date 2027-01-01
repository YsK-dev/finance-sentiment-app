from typing import List

from fastapi import APIRouter, Body, HTTPException
from app.models.schemas import MAX_BATCH, SentimentRequest, SentimentResponse, Text, YouTubeTranscriptRequest
from app.services.data_collector import data_collector
from app.services.sentiment_analyzer import sentiment_analyzer

router = APIRouter()

@router.post("/analyze", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):
    """Analyze sentiment of financial text"""
    try:
        result = await sentiment_analyzer.analyze_sentiment(request.text)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sentiment analysis failed: {str(e)}")

@router.post("/youtube/transcript")
async def get_youtube_sentiment(request: YouTubeTranscriptRequest):
    """Get and analyze YouTube video transcript"""
    try:
        # Get transcript
        transcript = await data_collector.get_youtube_transcript(
            request.video_id, 
            request.language
        )
        
        if not transcript:
            raise HTTPException(
                status_code=404, 
                detail=f"No transcript in '{request.language}' for video {request.video_id}, and none that YouTube can translate into it."
            )
        
        # Score the whole transcript in pieces, not only its first 512 tokens
        sentiment_result = await sentiment_analyzer.analyze_long_text(transcript)
        
        return {
            "video_id": request.video_id,
            "transcript_preview": transcript[:200] + "..." if len(transcript) > 200 else transcript,
            "sentiment": sentiment_result.model_dump()
        }
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"YouTube analysis failed: {str(e)}"
        )

@router.post("/batch")
async def analyze_batch_sentiment(texts: List[Text] = Body(..., max_length=MAX_BATCH)):
    """Analyze sentiment for multiple texts"""
    try:
        results = await sentiment_analyzer.analyze_batch(texts)
        return {"results": [result.model_dump() for result in results]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch analysis failed: {str(e)}")
