using analyze_sport_game.Models;

namespace analyze_sport_game.Services
{
    // Python 서버 통신을 위한 인터페이스
    public interface IAnalysisService
    {
        Task<bool> StartAnalysisAsync(string videoPath);
        Task<AnalysisData?> GetUpdateAsync();
        Task SelectPlayerAsync(string trackId);
    }
}