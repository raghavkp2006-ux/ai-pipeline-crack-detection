import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, ScrollView, Dimensions } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useFocusEffect } from '@react-navigation/native';
import { PieChart, LineChart } from 'react-native-chart-kit';
import { HistoryItem } from '../types';
import { CONFIG } from '../config';

const screenWidth = Dimensions.get("window").width;

export default function StatsScreen() {
  const [history, setHistory] = useState<HistoryItem[]>([]);

  useFocusEffect(
    useCallback(() => {
      loadHistory();
    }, [])
  );

  const loadHistory = async () => {
    try {
      const data = await AsyncStorage.getItem('history');
      if (data) {
        setHistory(JSON.parse(data));
      }
    } catch (e) {
      console.error(e);
    }
  };

  const total = history.length;
  const cracked = history.filter(h => h.defects.length > 0).length;
  const safe = total - cracked;

  const pieData = [
    {
      name: "Defects",
      population: cracked,
      color: CONFIG.theme.colors.accentRed,
      legendFontColor: CONFIG.theme.colors.text,
      legendFontSize: 14
    },
    {
      name: "Safe",
      population: safe,
      color: CONFIG.theme.colors.accentGreen,
      legendFontColor: CONFIG.theme.colors.text,
      legendFontSize: 14
    }
  ];

  // Prepare line chart data (defects detected over time, last 6 entries max)
  const lineData = history.slice(0, 6).reverse().map(h => h.defects.length);
  const lineLabels = history.slice(0, 6).reverse().map(h => {
    const d = new Date(h.timestamp);
    return `${d.getHours()}:${d.getMinutes()}`;
  });

  return (
    <ScrollView style={styles.container}>
      <Text style={styles.title}>Statistics</Text>
      
      <View style={styles.summaryCard}>
        <Text style={styles.summaryTitle}>Total Analyses</Text>
        <Text style={styles.summaryNumber}>{total}</Text>
      </View>

      {total > 0 && (
        <>
          <View style={styles.chartContainer}>
            <Text style={styles.chartTitle}>Defect Breakdown</Text>
            <PieChart
              data={pieData}
              width={screenWidth - 40}
              height={200}
              chartConfig={{
                color: (opacity = 1) => `rgba(255, 255, 255, ${opacity})`,
              }}
              accessor={"population"}
              backgroundColor={"transparent"}
              paddingLeft={"15"}
              absolute
            />
          </View>

          {lineData.length > 1 && (
            <View style={styles.chartContainer}>
              <Text style={styles.chartTitle}>Recent Defect Trend</Text>
              <LineChart
                data={{
                  labels: lineLabels,
                  datasets: [{ data: lineData }]
                }}
                width={screenWidth - 40}
                height={220}
                chartConfig={{
                  backgroundColor: CONFIG.theme.colors.surface,
                  backgroundGradientFrom: CONFIG.theme.colors.surface,
                  backgroundGradientTo: CONFIG.theme.colors.surfaceHover,
                  decimalPlaces: 0,
                  color: (opacity = 1) => `rgba(239, 68, 68, ${opacity})`,
                  labelColor: (opacity = 1) => `rgba(255, 255, 255, ${opacity})`,
                  style: { borderRadius: 16 }
                }}
                bezier
                style={{
                  marginVertical: 8,
                  borderRadius: 16
                }}
              />
            </View>
          )}
        </>
      )}
      
      {total === 0 && (
        <Text style={styles.emptyText}>No data available yet. Analyze some images to see stats.</Text>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: CONFIG.theme.colors.background,
    padding: 20,
    paddingTop: 60,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: CONFIG.theme.colors.text,
    marginBottom: 20,
  },
  summaryCard: {
    backgroundColor: CONFIG.theme.colors.surface,
    padding: 20,
    borderRadius: 12,
    alignItems: 'center',
    marginBottom: 20,
    borderWidth: 1,
    borderColor: CONFIG.theme.colors.border,
  },
  summaryTitle: {
    color: CONFIG.theme.colors.textMuted,
    fontSize: 16,
    marginBottom: 5,
  },
  summaryNumber: {
    color: CONFIG.theme.colors.text,
    fontSize: 36,
    fontWeight: 'bold',
  },
  chartContainer: {
    backgroundColor: CONFIG.theme.colors.surface,
    borderRadius: 16,
    padding: 10,
    marginBottom: 20,
    borderWidth: 1,
    borderColor: CONFIG.theme.colors.border,
  },
  chartTitle: {
    color: CONFIG.theme.colors.text,
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 10,
    marginLeft: 10,
  },
  emptyText: {
    color: CONFIG.theme.colors.textMuted,
    textAlign: 'center',
    marginTop: 40,
  }
});
