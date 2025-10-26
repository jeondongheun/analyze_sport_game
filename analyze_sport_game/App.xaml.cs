// 👈 필요한 네임스페이스 4개 (가장 중요!)
using analyze_sport_game.Services;
using analyze_sport_game.ViewModels;
using analyze_sport_game.Views;
using System.Windows;

namespace analyze_sport_game
{
    public partial class App : Application
    {
        // 🚨 이 메서드를 추가하거나 덮어씁니다.
        protected override void OnStartup(StartupEventArgs e)
        {
            base.OnStartup(e);

            // --- 1. 모든 서비스의 실제 인스턴스 생성 ---
            // (이제 파일 이름을 확인했으므로 정확한 클래스 사용)
            IAnalysisService analysisService = new AnalysisService();
            IVideoWindowService videoWindowService = new VideoWindowService();
            IDialogService dialogService = new DialogService();

            // --- 2. ViewModel 생성 및 서비스 주입 ---
            // (서비스가 주입되는 생성자를 수동으로 호출)
            MainViewModel mainViewModel = new MainViewModel(
                analysisService,
                videoWindowService,
                dialogService
            );

            // --- 3. View(창) 생성 및 DataContext 연결 ---
            MainWindow mainWindow = new MainWindow
            {
                // View가 참조할 ViewModel을 지정
                DataContext = mainViewModel
            };

            // --- 4. 메인 창 띄우기 ---
            mainWindow.Show();

            // (참고: VideoWindow는 MainViewModel 생성자 내부에서
            //  videoWindowService.Show()를 통해 자동으로 뜹니다)
        }
    }
}