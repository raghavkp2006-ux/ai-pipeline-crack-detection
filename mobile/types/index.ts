import { DefectResult } from '../services/api';

export type RootStackParamList = {
  HomeTabs: undefined;
  ResultScreen: { 
    imageUri: string; 
    defects: DefectResult[];
    timestamp: number;
  };
};

export type BottomTabParamList = {
  Home: undefined;
  History: undefined;
  Stats: undefined;
};

export interface HistoryItem {
  id: string;
  imageUri: string;
  defects: DefectResult[];
  timestamp: number;
}
