using analyze_sport_game.Views;

namespace analyze_sport_game.Services
{
    // VideoWindow 객체를 직접 관리
    public class VideoWindowService : IVideoWindowService
    {
        private VideoWindow _videoWindow;

        public VideoWindowService()
        {
            // UI 스레드에서 생성되도록 보장 (App.xaml.cs에서 호출)
            _videoWindow = new VideoWindow();
        }

        public void Show()
        {
            _videoWindow.Show();
        }

        public void UpdateFrame(string base64Image)
        {
            // VideoWindow의 UI 스레드에서 실행되도록 위임
            _videoWindow.Dispatcher.Invoke(() =>
            {
                _videoWindow.UpdateFrame(base64Image);
            });
        }

        public bool IsWindowClosed()
        {
            return _videoWindow.IsClosed;
        }
    }
}