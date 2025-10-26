using System.Text.Json.Serialization;

namespace analyze_sport_game.Models
{
    // Python 서버에서 받는 JSON 데이터 구조
    public class AnalysisData
    {
        [JsonPropertyName("frame_base64")]
        public string FrameBase64 { get; set; }

        [JsonPropertyName("players")]
        public List<PlayerInfo> Players { get; set; }
    }
}