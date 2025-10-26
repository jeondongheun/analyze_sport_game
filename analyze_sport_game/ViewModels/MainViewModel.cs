using analyze_sport_game.Helpers;
using analyze_sport_game.Models;
using analyze_sport_game.Services;
using System.Collections.ObjectModel;
using System.IO;
using System.Windows.Input;
using System.Windows.Threading;

namespace analyze_sport_game.ViewModels
{
    public class MainViewModel : ViewModelBase
    {
        // --- 서비스 ---
        private readonly IAnalysisService _analysisService;
        private readonly IVideoWindowService _videoWindowService;
        private readonly IDialogService _dialogService;

        // --- 타이머 ---
        private readonly DispatcherTimer _analysisTimer;

        // --- 내부 변수 ---
        private string _fullVideoPath = ""; // 👈 [수정 1] 비디오의 '전체 경로'를 저장할 변수

        // --- UI 바인딩 속성 ---
        private string _selectedVideoPath = "선택된 비디오 없음";
        public string SelectedVideoPath
        {
            get => _selectedVideoPath;
            set => SetProperty(ref _selectedVideoPath, value);
        }

        private bool _canStartAnalysis = false;
        public bool CanStartAnalysis
        {
            get => _canStartAnalysis;
            set => SetProperty(ref _canStartAnalysis, value);
        }

        private string _statusText = "대기 중...";
        public string StatusText
        {
            get => _statusText;
            set => SetProperty(ref _statusText, value);
        }

        public ObservableCollection<PlayerInfo> Players { get; } = new ObservableCollection<PlayerInfo>();

        private PlayerInfo? _selectedPlayer;
        public PlayerInfo? SelectedPlayer
        {
            get => _selectedPlayer;
            set
            {
                if (SetProperty(ref _selectedPlayer, value) && _selectedPlayer != null)
                {
                    // 선수가 선택되면 즉시 Python 서버에 알림
                    _analysisService.SelectPlayerAsync(_selectedPlayer.Id);
                }
            }
        }

        // --- UI 바인딩 커맨드 ---
        public ICommand LoadVideoCommand { get; }
        public RelayCommand StartAnalysisCommand { get; } // CanExecute 업데이트를 위해 RelayCommand 타입

        // --- 생성자 (서비스 주입) ---
        // 👈 [추가 1] XAML 디자이너(미리보기)를 위한 "빈 생성자"
        public MainViewModel()
        {
            // 이 생성자는 Visual Studio 미리보기에서만 사용됩니다.
            // 여기에 미리보기용 가짜 데이터를 넣을 수 있습니다.
            // 예시:
            // SelectedVideoPath = "미리보기 비디오.mp4";
            // Players.Add(new PlayerInfo { JerseyNumber = "7", Distance = 1234.5, Condition = "좋음" });
            // Players.Add(new PlayerInfo { JerseyNumber = "10", Distance = 987.6, Condition = "보통" });
            // StatusText = "미리보기 상태";
        }

        // 👈 [추가 2] 기존 생성자 (실제 프로그램 실행 시 사용)
        public MainViewModel(IAnalysisService analysisService, IVideoWindowService videoWindowService, IDialogService dialogService)
        {
            _analysisService = analysisService;
            _videoWindowService = videoWindowService;
            _dialogService = dialogService;

            // 비디오 창 띄우기
            _videoWindowService.Show();

            // 커맨드 초기화
            LoadVideoCommand = new RelayCommand(ExecuteLoadVideo);
            StartAnalysisCommand = new RelayCommand(ExecuteStartAnalysis, (_) => CanStartAnalysis);

            // 타이머 초기화
            _analysisTimer = new DispatcherTimer
            {
                Interval = TimeSpan.FromMilliseconds(100) // 0.1초마다
            };
            _analysisTimer.Tick += AnalysisTimer_Tick;
        }

        // --- 커맨드 실행 로직 ---
        private void ExecuteLoadVideo(object? parameter)
        {
            string? filePath = _dialogService.OpenVideoFile();
            if (filePath != null)
            {
                _fullVideoPath = filePath; // 👈 [수정 3a] 서버로 보낼 '전체 경로'를 저장
                SelectedVideoPath = Path.GetFileName(filePath); // UI에는 '파일 이름'만 표시
                CanStartAnalysis = true; // UI 업데이트
                StatusText = "비디오 로드 완료. 분석을 시작하세요.";
                StartAnalysisCommand.RaiseCanExecuteChanged(); // "분석 시작" 버튼 활성화
            }
        }

        private async void ExecuteStartAnalysis(object? parameter)
        {
            CanStartAnalysis = false;
            StartAnalysisCommand.RaiseCanExecuteChanged();
            StatusText = "Python 서버에 분석 요청 중...";

            // 👈 [수정 3b] '논리 오류' 해결: _dialogService.OpenVideoFile() 대신 저장해둔 _fullVideoPath 변수를 사용
            bool success = await _analysisService.StartAnalysisAsync(_fullVideoPath);


            if (success)
            {
                StatusText = "분석 시작! 실시간 데이터 수신 중.";
                _analysisTimer.Start();
            }
            else
            {
                StatusText = "서버가 분석 시작에 실패했습니다.";
                CanStartAnalysis = true;
                StartAnalysisCommand.RaiseCanExecuteChanged();
            }
        }

        // --- 타이머 실행 로직 ---
        private async void AnalysisTimer_Tick(object? sender, EventArgs e)
        {
            if (_videoWindowService.IsWindowClosed())
            {
                _analysisTimer.Stop();
                StatusText = "비디오 창이 닫혀 분석을 중지합니다.";
                return;
            }

            var analysisData = await _analysisService.GetUpdateAsync();
            if (analysisData == null) return;

            // 1. 비디오 프레임 업데이트
            _videoWindowService.UpdateFrame(analysisData.FrameBase64);

            // 2. 선수 목록 업데이트 (핵심)
            foreach (var updatedPlayer in analysisData.Players)
            {
                var existingPlayer = Players.FirstOrDefault(p => p.Id == updatedPlayer.Id);

                if (existingPlayer != null)
                {
                    // 이미 있는 선수 -> 속성만 업데이트
                    existingPlayer.JerseyNumber = updatedPlayer.JerseyNumber;
                    existingPlayer.Distance = updatedPlayer.Distance;
                    existingPlayer.Condition = updatedPlayer.Condition;
                }
                else
                {
                    // 새로 감지된 선수 -> 컬렉션에 추가
                    if (!string.IsNullOrEmpty(updatedPlayer.JerseyNumber))
                    {
                        Players.Add(updatedPlayer);
                    }
                }
            }
        }
    }
}