using analyze_sport_game.Models;
using System.Net.Http;
using System.Net.Http.Json;

namespace analyze_sport_game.Services
{
    // HttpClient를 사용한 실제 서버 통신 로직
    public class AnalysisService : IAnalysisService
    {
        private readonly HttpClient _httpClient;
        private const string PYTHON_SERVER_URL = "http://127.0.0.1:5000";

        public AnalysisService()
        {
            _httpClient = new HttpClient { Timeout = TimeSpan.FromSeconds(5) };
        }

        public async Task<bool> StartAnalysisAsync(string videoPath)
        {
            try
            {
                var payload = new { video_path = videoPath };
                var response = await _httpClient.PostAsJsonAsync($"{PYTHON_SERVER_URL}/start_analysis", payload);
                return response.IsSuccessStatusCode;
            }
            catch { return false; }
        }

        public async Task<AnalysisData?> GetUpdateAsync()
        {
            try
            {
                return await _httpClient.GetFromJsonAsync<AnalysisData>($"{PYTHON_SERVER_URL}/get_update");
            }
            catch { return null; }
        }

        public async Task SelectPlayerAsync(string trackId)
        {
            try
            {
                var payload = new { track_id = trackId };
                await _httpClient.PostAsJsonAsync($"{PYTHON_SERVER_URL}/select_player", payload);
            }
            catch { /* (오류 무시) */ }
        }
    }
}