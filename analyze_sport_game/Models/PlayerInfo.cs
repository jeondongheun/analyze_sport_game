using analyze_sport_game.ViewModels; // ViewModelBase 상속

namespace analyze_sport_game.Models
{
    // 선수 한 명의 데이터 (UI와 바인딩됨)
    public class PlayerInfo : ViewModelBase
    {
        private string _id;
        public string Id
        {
            get => _id;
            set => SetProperty(ref _id, value);
        }

        private string _jerseyNumber;
        public string JerseyNumber
        {
            get => _jerseyNumber;
            set => SetProperty(ref _jerseyNumber, value);
        }

        private double _distance;
        public double Distance
        {
            get => _distance;
            set => SetProperty(ref _distance, value);
        }

        private string _condition;
        public string Condition
        {
            get => _condition;
            set => SetProperty(ref _condition, value);
        }
    }
}