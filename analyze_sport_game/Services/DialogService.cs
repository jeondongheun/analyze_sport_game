using analyze_sport_game.Services;
using Microsoft.Win32;

namespace analyze_sport_game.Services
{
    // OpenFileDialog를 ViewModel에서 분리
    public class DialogService : IDialogService
    {
        public string? OpenVideoFile()
        {
            OpenFileDialog openFileDialog = new OpenFileDialog
            {
                Filter = "Video Files (*.mp4;*.mkv;*.avi)|*.mp4;*.mkv;*.avi|All Files (*.*)|*.*"
            };

            if (openFileDialog.ShowDialog() == true)
            {
                return openFileDialog.FileName;
            }
            return null;
        }
    }
}