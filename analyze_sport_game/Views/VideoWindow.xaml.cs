using System.IO;
using System.Windows;
using System.Windows.Media.Imaging;

namespace analyze_sport_game.Views
{
    public partial class VideoWindow : Window
    {
        public bool IsClosed { get; private set; } = false;

        public VideoWindow()
        {
            InitializeComponent();
        }

        // 서비스가 이 메서드를 호출하여 프레임을 업데이트
        public void UpdateFrame(string base64Image)
        {
            if (string.IsNullOrEmpty(base64Image)) return;

            try
            {
                byte[] imageBytes = Convert.FromBase64String(base64Image);
                using (var ms = new MemoryStream(imageBytes))
                {
                    var bitmapImage = new BitmapImage();
                    bitmapImage.BeginInit();
                    bitmapImage.CacheOption = BitmapCacheOption.OnLoad;
                    bitmapImage.StreamSource = ms;
                    bitmapImage.EndInit();
                    bitmapImage.Freeze(); // 스레드 간 액세스를 위해 고정
                    VideoFrameImage.Source = bitmapImage;
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"프레임 업데이트 오류: {ex.Message}");
            }
        }

        private void Window_Closing(object sender, System.ComponentModel.CancelEventArgs e)
        {
            IsClosed = true;
        }
    }
}