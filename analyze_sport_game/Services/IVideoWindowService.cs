namespace analyze_sport_game.Services
{
    // VideoWindow를 제어하기 위한 인터페이스
    public interface IVideoWindowService
    {
        void Show();
        void UpdateFrame(string base64Image);
        bool IsWindowClosed();
    }
}